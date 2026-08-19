package com.rockhammerlabs.changdao.platform

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class RemoteModelHttpRangeTest {
    @Test
    fun `206 accepts only the requested start and declared object size`() {
        val request = RemoteModelHttpRange.Request(
            localBytes = 8_388_608,
            totalBytes = 20_000_000,
            requestedEndInclusive = 16_777_215,
            ifRangeETag = "\"model-v1\"",
        )

        assertEquals(
            RemoteModelHttpRange.Decision.Append(
                start = 8_388_608,
                endInclusive = 16_777_215,
                totalBytes = 20_000_000,
                etag = "\"model-v1\"",
            ),
            RemoteModelHttpRange.decide(
                request,
                RemoteModelHttpRange.Response(
                    statusCode = 206,
                    contentRange = "bytes 8388608-16777215/20000000",
                    contentLength = 8_388_608,
                    etag = "\"model-v1\"",
                ),
            ),
        )

        listOf(
            "bytes 0-8388607/20000000",
            "bytes 8388608-16777215/19999999",
            "bytes 8388608-16777214/20000000",
            "not-a-content-range",
        ).forEach { contentRange ->
            assertTrue(
                RemoteModelHttpRange.decide(
                    request,
                    RemoteModelHttpRange.Response(
                        statusCode = 206,
                        contentRange = contentRange,
                        contentLength = 8_388_608,
                        etag = "\"model-v1\"",
                    ),
                ) is RemoteModelHttpRange.Decision.InvalidResponse,
            )
        }
    }

    @Test
    fun `200 while resuming resets instead of appending`() {
        val decision = RemoteModelHttpRange.decide(
            RemoteModelHttpRange.Request(
                localBytes = 8_388_608,
                totalBytes = 20_000_000,
                requestedEndInclusive = 16_777_215,
                ifRangeETag = "\"model-v1\"",
            ),
            RemoteModelHttpRange.Response(
                statusCode = 200,
                contentLength = 20_000_000,
                etag = "\"model-v1\"",
            ),
        )

        assertEquals(
            RemoteModelHttpRange.Decision.Reset("Server ignored the resume range"),
            decision,
        )
    }

    @Test
    fun `416 verifies only when local length already equals the object`() {
        val complete = RemoteModelHttpRange.Request(
            localBytes = 20_000_000,
            totalBytes = 20_000_000,
            requestedEndInclusive = null,
            ifRangeETag = "\"model-v1\"",
        )
        val incomplete = complete.copy(localBytes = 8_388_608)
        val response = RemoteModelHttpRange.Response(
            statusCode = 416,
            contentRange = "bytes */20000000",
            etag = "\"model-v1\"",
        )

        assertEquals(RemoteModelHttpRange.Decision.VerifyComplete, RemoteModelHttpRange.decide(complete, response))
        assertTrue(RemoteModelHttpRange.decide(incomplete, response) is RemoteModelHttpRange.Decision.Reset)
    }

    @Test
    fun `changed or missing ETag resets a resumed transfer`() {
        val request = RemoteModelHttpRange.Request(
            localBytes = 8_388_608,
            totalBytes = 20_000_000,
            requestedEndInclusive = 16_777_215,
            ifRangeETag = "\"model-v1\"",
        )

        listOf("\"model-v2\"", null).forEach { responseETag ->
            val decision = RemoteModelHttpRange.decide(
                request,
                RemoteModelHttpRange.Response(
                    statusCode = 206,
                    contentRange = "bytes 8388608-16777215/20000000",
                    contentLength = 8_388_608,
                    etag = responseETag,
                ),
            )
            assertTrue(decision is RemoteModelHttpRange.Decision.Reset)
        }
    }
}
