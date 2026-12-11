import AVFoundation
import Foundation

public enum NarrationPlaybackError: Error, Equatable {
    case cannotStart
    case decodingFailed
}

public struct NarrationPlaybackSnapshot: Equatable, Sendable {
    public let segmentIndex: Int
    public let completedSegments: Int
    public let totalSegments: Int
    public let currentText: String?
    public let highlightedCharacters: Int
    public let elapsed: Double
    public let duration: Double

    public var progress: Double { min(1, max(0, elapsed / duration)) }
    public var characterProgress: Double {
        guard let currentText, !currentText.isEmpty else { return 0 }
        return Double(highlightedCharacters) / Double(currentText.count)
    }
}

extension NarrationCueSheet {
    public func playbackSnapshot(at time: Double) -> NarrationPlaybackSnapshot {
        let elapsed = time.isFinite ? min(duration, max(0, time)) : 0
        guard elapsed < duration, !segments.isEmpty else {
            return NarrationPlaybackSnapshot(segmentIndex: segments.count, completedSegments: segments.count,
                totalSegments: segments.count, currentText: nil, highlightedCharacters: 0,
                elapsed: elapsed, duration: duration)
        }
        var lower = 0
        var upper = segments.count
        while lower < upper {
            let middle = (lower + upper) / 2
            if segments[middle].start <= elapsed { lower = middle + 1 } else { upper = middle }
        }
        let index = max(0, lower - 1)
        let segment = segments[index]
        return NarrationPlaybackSnapshot(segmentIndex: index,
            completedSegments: index + (elapsed >= segment.end ? 1 : 0), totalSegments: segments.count,
            currentText: segment.text, highlightedCharacters: segment.highlightedCharacterCount(at: elapsed),
            elapsed: elapsed, duration: duration)
    }
}

@MainActor
protocol RecordedPlaybackDevice: AnyObject {
    var currentTime: Double { get set }
    var duration: Double { get }
    var rate: Float { get set }
    var onCompletion: (@MainActor (Bool) -> Void)? { get set }
    func prepareToPlay() -> Bool
    func play() -> Bool
    func pause()
    func stop()
}

/// One continuous local file per reading avoids sentence-to-sentence synthesis
/// gaps. Word highlights follow the decoder clock, not a wall-clock estimate.
@MainActor
public final class RecordedNarrationPlayer {
    public private(set) var isPlaying = false
    public private(set) var isPaused = false
    public private(set) var snapshot: NarrationPlaybackSnapshot?
    public var onProgress: (@MainActor (NarrationPlaybackSnapshot) -> Void)?
    public var onStarted: (@MainActor () -> Void)?
    public var onFinished: (@MainActor () -> Void)?
    public var onFailure: (@MainActor (any Error) -> Void)?

    private let deviceFactory: @MainActor (URL) throws -> any RecordedPlaybackDevice
    private let activateAudio: @MainActor () throws -> Void
    private let deactivateAudio: @MainActor () -> Void
    private var ownsAudioSession = false
    private var device: (any RecordedPlaybackDevice)?
    private var cues: NarrationCueSheet?
    private var generation = UUID()
    private var ticker: Task<Void, Never>?

    public convenience init() {
        self.init(deviceFactory: { try NativeRecordedPlaybackDevice(url: $0) },
            activateAudio: {
                #if os(iOS)
                    let session = AVAudioSession.sharedInstance()
                    try session.setCategory(.playback, mode: .spokenAudio)
                    try session.setActive(true)
                #endif
            },
            deactivateAudio: {
                #if os(iOS)
                    try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
                #endif
            })
    }

    init(deviceFactory: @escaping @MainActor (URL) throws -> any RecordedPlaybackDevice,
         activateAudio: @escaping @MainActor () throws -> Void = {},
         deactivateAudio: @escaping @MainActor () -> Void = {}) {
        self.deviceFactory = deviceFactory
        self.activateAudio = activateAudio
        self.deactivateAudio = deactivateAudio
    }

    public func play(fileURL: URL, cues: NarrationCueSheet, scriptSHA256: String,
                     spokenSegments: [String], startIndex: Int = 0, rateScale: Double = 1) throws {
        stop()
        guard fileURL.isFileURL else { throw NarrationAssetError.unsafePath }
        try cues.validate(scriptSHA256: scriptSHA256, spokenSegments: spokenSegments)
        guard cues.segments.indices.contains(startIndex) else { throw NarrationAssetError.invalidTimeline }
        let device = try deviceFactory(fileURL)
        guard device.duration.isFinite, abs(device.duration - cues.duration) <= max(0.25, cues.duration * 0.005)
        else { throw NarrationAssetError.invalidTimeline }
        let token = generation
        device.onCompletion = { [weak self] success in self?.complete(success: success, generation: token) }
        device.rate = Float(rateScale.isFinite ? min(2, max(0.5, rateScale)) : 1)
        device.currentTime = cues.segments[startIndex].start
        self.device = device
        self.cues = cues
        try beginOutput(device, prepare: true)
        isPlaying = true
        refresh()
        startTicker()
        onStarted?()
    }

    public func pause() {
        guard isPlaying else { return }
        device?.pause()
        refresh()
        ticker?.cancel()
        ticker = nil
        isPlaying = false
        isPaused = true
        releaseAudio()
    }

    public func resume() throws {
        guard isPaused, let device else { return }
        try beginOutput(device, prepare: false)
        isPlaying = true
        isPaused = false
        startTicker()
        onStarted?()
    }

    #if DEBUG
    /// Diagnostic seeking never starts audio or changes playback ownership.
    @discardableResult
    func seekWhilePaused(to seconds: Double) -> Bool {
        guard isPaused, seconds.isFinite, let device, let cues else { return false }
        let lastPlayable = max(0, min(device.duration, cues.duration) - 0.01)
        device.currentTime = min(lastPlayable, max(0, seconds))
        refresh()
        return true
    }
    #endif

    public func setRate(_ rate: Double) {
        guard rate.isFinite else { return }
        device?.rate = Float(min(2, max(0.5, rate)))
    }

    public func stop() {
        generation = UUID()
        ticker?.cancel()
        ticker = nil
        device?.onCompletion = nil
        device?.stop()
        device = nil
        cues = nil
        snapshot = nil
        isPlaying = false
        isPaused = false
        releaseAudio()
    }

    private func beginOutput(_ device: any RecordedPlaybackDevice, prepare: Bool) throws {
        // Checking the file, asking for consent and downloading are not audio
        // output. Acquire only when the validated decoder is about to play.
        do {
            try activateAudio()
            ownsAudioSession = true
            guard (!prepare || device.prepareToPlay()), device.play() else {
                throw NarrationPlaybackError.cannotStart
            }
        } catch {
            stop()
            throw NarrationPlaybackError.cannotStart
        }
    }

    private func releaseAudio() {
        guard ownsAudioSession else { return }
        ownsAudioSession = false
        deactivateAudio()
    }

    func refresh() {
        guard let device, let cues else { return }
        let next = cues.playbackSnapshot(at: device.currentTime)
        snapshot = next
        onProgress?(next)
    }

    private func startTicker() {
        ticker?.cancel()
        ticker = Task { @MainActor [weak self] in
            while !Task.isCancelled {
                do { try await Task.sleep(for: .milliseconds(80)) } catch { return }
                guard !Task.isCancelled, let self, self.isPlaying else { return }
                self.refresh()
            }
        }
    }

    private func complete(success: Bool, generation token: UUID) {
        guard token == generation else { return }
        if success, let cues {
            onProgress?(cues.playbackSnapshot(at: cues.duration))
            stop()
            onFinished?()
        } else {
            stop()
            onFailure?(NarrationPlaybackError.decodingFailed)
        }
    }
}

@MainActor
private final class NativeRecordedPlaybackDevice: NSObject, RecordedPlaybackDevice, AVAudioPlayerDelegate {
    private let audio: AVAudioPlayer
    var onCompletion: (@MainActor (Bool) -> Void)?
    var currentTime: Double {
        get { audio.currentTime }
        set { audio.currentTime = newValue }
    }
    var duration: Double { audio.duration }
    var rate: Float {
        get { audio.rate }
        set { audio.rate = newValue }
    }

    init(url: URL) throws {
        audio = try AVAudioPlayer(contentsOf: url, fileTypeHint: AVFileType.m4a.rawValue)
        super.init()
        audio.enableRate = true
        audio.delegate = self
    }
    func prepareToPlay() -> Bool { audio.prepareToPlay() }
    func play() -> Bool { audio.play() }
    func pause() { audio.pause() }
    func stop() { audio.stop() }

    nonisolated func audioPlayerDidFinishPlaying(_: AVAudioPlayer, successfully flag: Bool) {
        Task { @MainActor [weak self] in self?.onCompletion?(flag) }
    }

    nonisolated func audioPlayerDecodeErrorDidOccur(_: AVAudioPlayer, error _: (any Error)?) {
        Task { @MainActor [weak self] in self?.onCompletion?(false) }
    }
}
