import Foundation
import os

/// Local-only, low-frequency diagnostics for remote model delivery and native
/// TTS initialization. Values are restricted to signed manifest metadata,
/// controlled result labels, and numeric counters; never pass content, URLs,
/// paths, identifiers, or raw error descriptions here.
enum AudioDiagnostics {
    private static let modelLog = Logger(
        subsystem: "com.rockhammerlabs.daodejing",
        category: "remote-model"
    )
    private static let nativeLog = Logger(
        subsystem: "com.rockhammerlabs.daodejing",
        category: "tts-native"
    )

    #if os(iOS)
        private static let platform = "ios"
    #else
        private static let platform = "other"
    #endif

    static func remoteModel(
        _ event: String,
        release: String,
        object: String,
        status: Int = 0,
        bytes: Int64 = 0,
        availableBytes: Int64 = -1,
        retry: Int = 0,
        durationMilliseconds: Int64 = 0,
        result: String,
        failure: Bool = false
    ) {
        if failure {
            modelLog.error(
                """
                event=\(event, privacy: .public) platform=\(platform, privacy: .public) \
                release=\(release, privacy: .public) object=\(object, privacy: .public) \
                status=\(status) bytes=\(bytes) available_bytes=\(availableBytes) \
                retry=\(retry) duration_ms=\(durationMilliseconds) result=\(result, privacy: .public)
                """
            )
        } else {
            modelLog.info(
                """
                event=\(event, privacy: .public) platform=\(platform, privacy: .public) \
                release=\(release, privacy: .public) object=\(object, privacy: .public) \
                status=\(status) bytes=\(bytes) available_bytes=\(availableBytes) \
                retry=\(retry) duration_ms=\(durationMilliseconds) result=\(result, privacy: .public)
                """
            )
        }
    }

    static func nativeEngine(
        _ event: String,
        release: String,
        durationMilliseconds: Int64,
        result: String,
        failure: Bool = false
    ) {
        if failure {
            nativeLog.fault(
                """
                event=\(event, privacy: .public) platform=\(platform, privacy: .public) \
                release=\(release, privacy: .public) object=sherpa_onnx status=0 bytes=0 \
                retry=0 duration_ms=\(durationMilliseconds) result=\(result, privacy: .public)
                """
            )
        } else {
            nativeLog.info(
                """
                event=\(event, privacy: .public) platform=\(platform, privacy: .public) \
                release=\(release, privacy: .public) object=sherpa_onnx status=0 bytes=0 \
                retry=0 duration_ms=\(durationMilliseconds) result=\(result, privacy: .public)
                """
            )
        }
    }
}
