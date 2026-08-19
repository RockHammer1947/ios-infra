#if os(iOS)
    import Foundation
    import Testing
    @testable import Audio

    @Suite("Audio performance signposts")
    struct AudioPerformanceTests {
        @Test("Every synthesis is measured and the first synthesis is measured once")
        func firstSynthesisIsUnique() {
            let emitter = RecordingAudioSignpostEmitter()
            let recorder = AudioPerformanceRecorder(emitter: emitter)

            recorder.beginSynthesis().finish()
            recorder.beginSynthesis().finish()

            #expect(emitter.begun == [
                .synthesis,
                .firstSynthesis,
                .synthesis,
            ])
            #expect(emitter.ended == [
                .firstSynthesis,
                .synthesis,
                .synthesis,
            ])
        }

        @Test("An interval can be finished repeatedly without duplicating its end event")
        func intervalFinishIsIdempotent() {
            let emitter = RecordingAudioSignpostEmitter()
            let recorder = AudioPerformanceRecorder(emitter: emitter)
            let interval = recorder.begin(.modelLoad)

            interval.finish()
            interval.finish()

            #expect(emitter.begun == [.modelLoad])
            #expect(emitter.ended == [.modelLoad])
        }

        @Test("Signposts expose only a closed vocabulary and accept no runtime metadata")
        func privacySafeVocabulary() {
            #expect(AudioPerformanceOperation.allCases.map(\.rawValue) == [
                "model_download",
                "model_load",
                "synthesis",
                "first_synthesis",
            ])
        }
    }

    private final class RecordingAudioSignpostEmitter: AudioSignpostEmitting, @unchecked Sendable {
        private let lock = NSLock()
        private var begunStorage: [AudioPerformanceOperation] = []
        private var endedStorage: [AudioPerformanceOperation] = []

        var begun: [AudioPerformanceOperation] {
            lock.withLock { begunStorage }
        }

        var ended: [AudioPerformanceOperation] {
            lock.withLock { endedStorage }
        }

        func begin(_ operation: AudioPerformanceOperation) -> AudioPerformanceInterval {
            lock.withLock { begunStorage.append(operation) }
            return AudioPerformanceInterval(operation: operation) { [weak self] in
                self?.lock.withLock { self?.endedStorage.append(operation) }
            }
        }
    }
#endif
