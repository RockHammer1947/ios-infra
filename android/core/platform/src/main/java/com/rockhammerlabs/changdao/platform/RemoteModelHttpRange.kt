package com.rockhammerlabs.changdao.platform

/**
 * Validates the HTTP metadata for one immutable model range before its body is
 * handed to the model store. Decisions are deliberately independent of an HTTP
 * client so retries and resume edge cases can be tested without Android I/O.
 */
object RemoteModelHttpRange {
    data class Request(
        val localBytes: Long,
        val totalBytes: Long,
        val requestedEndInclusive: Long?,
        val ifRangeETag: String?,
    ) {
        init {
            require(localBytes in 0..totalBytes) { "localBytes is outside the object" }
            require(totalBytes > 0) { "totalBytes must be positive" }
            require(
                requestedEndInclusive == null ||
                    requestedEndInclusive in localBytes until totalBytes
            ) { "Invalid requested range end" }
        }
    }

    data class Response(
        val statusCode: Int,
        val contentRange: String? = null,
        val contentLength: Long? = null,
        val etag: String? = null,
    )

    sealed interface Decision {
        data class Append(
            val start: Long,
            val endInclusive: Long,
            val totalBytes: Long,
            val etag: String?,
        ) : Decision

        /** A non-range response is safe only when there is no local prefix. */
        data class WriteFresh(val totalBytes: Long, val etag: String?) : Decision

        data class Reset(val reason: String) : Decision

        data object VerifyComplete : Decision

        data class Retry(val reason: String) : Decision

        data class InvalidResponse(val reason: String) : Decision
    }

    fun decide(request: Request, response: Response): Decision {
        if (
            request.localBytes > 0 && request.ifRangeETag != null &&
            response.etag != request.ifRangeETag
        ) {
            return Decision.Reset(
                if (response.etag == null) "Resume response omitted its ETag" else "Remote ETag changed",
            )
        }

        return when (response.statusCode) {
            200 -> decideFullResponse(request, response)
            206 -> decidePartialResponse(request, response)
            416 -> decideUnsatisfiedRange(request, response)
            429 -> Decision.Retry("Remote server asked the app to wait")
            in 500..599 -> Decision.Retry("Remote server returned ${response.statusCode}")
            else -> Decision.InvalidResponse("Unexpected HTTP status ${response.statusCode}")
        }
    }

    private fun decideFullResponse(request: Request, response: Response): Decision {
        if (request.localBytes > 0) return Decision.Reset("Server ignored the resume range")
        if (request.requestedEndInclusive != request.totalBytes - 1) {
            return Decision.InvalidResponse("Server ignored the bounded chunk range")
        }
        if (response.contentLength != request.totalBytes) {
            return Decision.InvalidResponse("Full response length does not match the manifest")
        }
        return Decision.WriteFresh(request.totalBytes, response.etag)
    }

    private fun decidePartialResponse(request: Request, response: Response): Decision {
        val requestedEnd = request.requestedEndInclusive
            ?: return Decision.InvalidResponse("206 received without an outstanding range")
        if (request.localBytes == request.totalBytes) {
            return Decision.InvalidResponse("206 received for an already complete object")
        }
        val range = response.contentRange?.let(::parseSatisfiedRange)
            ?: return Decision.InvalidResponse("Missing or malformed Content-Range")
        if (range.start != request.localBytes) {
            return Decision.InvalidResponse("Content-Range starts at ${range.start}, expected ${request.localBytes}")
        }
        if (range.total != request.totalBytes) {
            return Decision.InvalidResponse("Content-Range total does not match the manifest")
        }
        if (range.endInclusive != requestedEnd) {
            return Decision.InvalidResponse("Content-Range end does not match the requested chunk")
        }
        val rangeLength = range.endInclusive - range.start + 1
        if (response.contentLength != null && response.contentLength != rangeLength) {
            return Decision.InvalidResponse("Content-Length does not match Content-Range")
        }
        return Decision.Append(range.start, range.endInclusive, range.total, response.etag)
    }

    private fun decideUnsatisfiedRange(request: Request, response: Response): Decision {
        val total = response.contentRange?.let(::parseUnsatisfiedTotal)
            ?: return Decision.InvalidResponse("416 omitted a valid object length")
        if (total != request.totalBytes) {
            return Decision.Reset("416 object length does not match the manifest")
        }
        return if (request.localBytes == request.totalBytes) {
            Decision.VerifyComplete
        } else {
            Decision.Reset("416 received before the local object was complete")
        }
    }

    private data class SatisfiedRange(val start: Long, val endInclusive: Long, val total: Long)

    private fun parseSatisfiedRange(value: String): SatisfiedRange? {
        val match = SatisfiedContentRange.matchEntire(value.trim()) ?: return null
        val start = match.groupValues[1].toLongOrNull() ?: return null
        val end = match.groupValues[2].toLongOrNull() ?: return null
        val total = match.groupValues[3].toLongOrNull() ?: return null
        if (start < 0 || end < start || total <= end) return null
        return SatisfiedRange(start, end, total)
    }

    private fun parseUnsatisfiedTotal(value: String): Long? {
        val match = UnsatisfiedContentRange.matchEntire(value.trim()) ?: return null
        return match.groupValues[1].toLongOrNull()?.takeIf { it > 0 }
    }

    private val SatisfiedContentRange = Regex("bytes\\s+(\\d+)-(\\d+)/(\\d+)", RegexOption.IGNORE_CASE)
    private val UnsatisfiedContentRange = Regex("bytes\\s+\\*/(\\d+)", RegexOption.IGNORE_CASE)
}
