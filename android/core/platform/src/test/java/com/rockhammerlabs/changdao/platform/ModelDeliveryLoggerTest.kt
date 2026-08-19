package com.rockhammerlabs.changdao.platform

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ModelDeliveryLoggerTest {
    @Test
    fun `structured line contains only bounded delivery metadata fields`() {
        val line = ModelDeliveryLogEvent(
            release = "melo-en\nprivate=text",
            objectKey = "melo/model.onnx?token=secret",
            status = ModelDeliveryLogStatus.ChunkComplete,
            verifiedBytes = 8L * 1024L * 1024L,
            retry = 2,
            result = ModelDeliveryLogResult.HashVerified,
        ).structuredLine()

        assertEquals(
            setOf("release", "object", "status", "verified_bytes", "retry", "result"),
            line.split(' ').map { it.substringBefore('=') }.toSet(),
        )
        assertTrue(line.contains("release=melo-en_private_text"))
        assertTrue(line.contains("object=melo/model.onnx_token_secret"))
        assertTrue(line.contains("status=chunk_complete"))
        assertTrue(line.contains("verified_bytes=8388608"))
        assertTrue(line.contains("retry=2"))
        assertTrue(line.contains("result=hash_verified"))
        assertFalse(line.contains('\n'))
        assertFalse(line.contains("chapter="))
        assertFalse(line.contains("account="))
        assertFalse(line.contains("device_id="))
    }

    @Test
    fun `missing object is explicit and negative counters are clamped`() {
        val line = ModelDeliveryLogEvent(
            release = "release-v1",
            objectKey = null,
            status = ModelDeliveryLogStatus.Enqueue,
            verifiedBytes = -1,
            retry = -1,
            result = ModelDeliveryLogResult.Enqueued,
        ).structuredLine()

        assertEquals(
            "release=release-v1 object=none status=enqueue verified_bytes=0 retry=0 result=enqueued",
            line,
        )
    }
}
