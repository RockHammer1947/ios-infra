#if os(iOS)
    import Foundation
    import MetricKit
    import os

    /// A closed vocabulary keeps production performance telemetry free of
    /// content, URLs, paths, user identifiers, and other runtime metadata.
    enum AudioPerformanceOperation: String, CaseIterable, Sendable {
        case modelDownload = "model_download"
        case modelLoad = "model_load"
        case synthesis
        case firstSynthesis = "first_synthesis"
    }

    final class AudioPerformanceInterval: @unchecked Sendable {
        let operation: AudioPerformanceOperation

        private let lock = NSLock()
        private let finishAction: () -> Void
        private var isFinished = false

        init(
            operation: AudioPerformanceOperation,
            finish: @escaping () -> Void
        ) {
            self.operation = operation
            finishAction = finish
        }

        func finish() {
            let shouldFinish = lock.withLock {
                guard !isFinished else { return false }
                isFinished = true
                return true
            }
            if shouldFinish {
                finishAction()
            }
        }

        deinit {
            finish()
        }
    }

    protocol AudioSignpostEmitting: Sendable {
        func begin(_ operation: AudioPerformanceOperation) -> AudioPerformanceInterval
    }

    private final class MetricKitAudioSignpostEmitter: AudioSignpostEmitting, @unchecked Sendable {
        private let log = MXMetricManager.makeLogHandle(category: "audio-performance")

        func begin(_ operation: AudioPerformanceOperation) -> AudioPerformanceInterval {
            let signpostID = OSSignpostID(log: log)
            emit(.begin, operation: operation, signpostID: signpostID)
            return AudioPerformanceInterval(operation: operation) { [weak self] in
                self?.emit(.end, operation: operation, signpostID: signpostID)
            }
        }

        private func emit(
            _ type: OSSignpostType,
            operation: AudioPerformanceOperation,
            signpostID: OSSignpostID
        ) {
            switch operation {
            case .modelDownload:
                mxSignpost(type, log: log, name: "ModelDownload", signpostID: signpostID)
            case .modelLoad:
                mxSignpost(type, log: log, name: "ModelLoad", signpostID: signpostID)
            case .synthesis:
                mxSignpost(type, log: log, name: "Synthesis", signpostID: signpostID)
            case .firstSynthesis:
                mxSignpost(type, log: log, name: "FirstSynthesis", signpostID: signpostID)
            }
        }
    }

    struct AudioSynthesisIntervals: Sendable {
        let synthesis: AudioPerformanceInterval
        let firstSynthesis: AudioPerformanceInterval?

        func finish() {
            firstSynthesis?.finish()
            synthesis.finish()
        }
    }

    final class AudioPerformanceRecorder: @unchecked Sendable {
        static let shared = AudioPerformanceRecorder(
            emitter: MetricKitAudioSignpostEmitter()
        )

        private let emitter: any AudioSignpostEmitting
        private let firstSynthesisLock = NSLock()
        private var didBeginFirstSynthesis = false

        init(emitter: any AudioSignpostEmitting) {
            self.emitter = emitter
        }

        func begin(_ operation: AudioPerformanceOperation) -> AudioPerformanceInterval {
            emitter.begin(operation)
        }

        func beginSynthesis() -> AudioSynthesisIntervals {
            let synthesis = begin(.synthesis)
            let isFirst = firstSynthesisLock.withLock {
                guard !didBeginFirstSynthesis else { return false }
                didBeginFirstSynthesis = true
                return true
            }
            return AudioSynthesisIntervals(
                synthesis: synthesis,
                firstSynthesis: isFirst ? begin(.firstSynthesis) : nil
            )
        }
    }
#else
    // Model-store/HTTP coordination is platform-independent. MetricKit is not
    // available on macOS, so the same call sites retain a no-upload no-op sink.
    enum AudioPerformanceOperation { case modelDownload, modelLoad, synthesis, firstSynthesis }
    final class AudioPerformanceInterval: @unchecked Sendable { func finish() {} }
    final class AudioPerformanceRecorder: @unchecked Sendable {
        static let shared = AudioPerformanceRecorder()
        func begin(_: AudioPerformanceOperation) -> AudioPerformanceInterval { AudioPerformanceInterval() }
    }
#endif
