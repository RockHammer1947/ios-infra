package com.rockhammerlabs.changdao.platform

import androidx.work.NetworkType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ModelDownloadWorkPlanTest {
    @Test
    fun `every dynamically appended worker is bounded by network and storage constraints`() {
        val manifest = RemoteModelManifest.decode(manifestJson).validated()

        val request = ModelDownloadWorkPlan.request()

        assertEquals(NetworkType.CONNECTED, request.workSpec.constraints.requiredNetworkType)
        assertTrue(request.workSpec.constraints.requiresStorageNotLow())
        assertTrue(ModelDownloadWorkPlan.TAG in request.tags)
        assertEquals("remote-model-test-v1", ModelDownloadWorkPlan.uniqueName(manifest))
    }

    @Test
    fun `only a completed chunk appends exactly one successor`() {
        val progressed = RemoteModelDownloadStep.Result.Progressed(3, 5)

        assertEquals(ModelDownloadWorkPlan.NextAction.AppendOne, ModelDownloadWorkPlan.nextAction(progressed))
        assertEquals(ModelDownloadWorkPlan.NextAction.Stop, ModelDownloadWorkPlan.nextAction(RemoteModelDownloadStep.Result.Ready))
        assertEquals(
            ModelDownloadWorkPlan.NextAction.Stop,
            ModelDownloadWorkPlan.nextAction(RemoteModelDownloadStep.Result.Retry("temporary")),
        )
    }

    private val manifestJson = """
        {
          "schemaVersion": 1,
          "release": "test-v1",
          "engine": "melo",
          "locale": "en",
          "baseURL": "https://models.example.com/test/",
          "files": [{
            "name": "model.onnx",
            "object": "model.onnx",
            "size": 5,
            "sha256": "0000000000000000000000000000000000000000000000000000000000000000",
            "chunks": [
              {"offset": 0, "size": 3, "sha256": "0000000000000000000000000000000000000000000000000000000000000000"},
              {"offset": 3, "size": 2, "sha256": "0000000000000000000000000000000000000000000000000000000000000000"}
            ]
          }],
          "installedSize": 5
        }
    """.trimIndent()
}
