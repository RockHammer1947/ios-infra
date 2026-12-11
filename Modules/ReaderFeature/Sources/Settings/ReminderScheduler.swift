import UserNotifications

/// Reconciles the latest preference with the system's pending reminder.
@MainActor
final class ReminderScheduler {
    static let identifier = "daily-reading-reminder"

    private static let live = ReminderScheduler(authorize: {
        (try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])) == true
    }, add: { request in
        await withCheckedContinuation { (completion: CheckedContinuation<Void, Never>) in
            UNUserNotificationCenter.current().add(request) { _ in completion.resume() }
        }
    }, remove: {
        UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: [identifier])
    })

    private struct Preference {
        let hour: Int
        let minute: Int
        let localeIdentifier: String
    }

    private let authorize: @MainActor () async -> Bool
    private let add: @MainActor (UNNotificationRequest) async -> Void
    private let remove: @MainActor () -> Void
    private var desired: Preference?
    private var revision = 0
    private var worker: Task<Void, Never>?

    init(authorize: @escaping @MainActor () async -> Bool,
         add: @escaping @MainActor (UNNotificationRequest) async -> Void,
         remove: @escaping @MainActor () -> Void) {
        self.authorize = authorize
        self.add = add
        self.remove = remove
    }

    @discardableResult
    func schedule(hour: Int, minute: Int, localeIdentifier: String) -> Task<Void, Never> {
        change(to: Preference(hour: hour, minute: minute, localeIdentifier: localeIdentifier))
    }

    @discardableResult
    func cancel() -> Task<Void, Never> {
        change(to: nil)
    }

    private func change(to preference: Preference?) -> Task<Void, Never> {
        desired = preference
        revision += 1
        if let worker { return worker }
        let task = Task { await reconcile() }
        worker = task
        return task
    }

    private func reconcile() async {
        defer { worker = nil }
        while true {
            let currentRevision = revision
            if let preference = desired {
                let granted = await authorize()
                // A newer preference or Off may have arrived during the system prompt.
                guard currentRevision == revision else { continue }
                if granted { await add(Self.request(for: preference)) }
            } else {
                remove()
            }
            // Serialize mutations: a late add must finish before Off can remove it.
            if currentRevision == revision { return }
        }
    }

    private static func request(for preference: Preference) -> UNNotificationRequest {
        let content = UNMutableNotificationContent()
        content.title = "Chang Dao"
        content.body = ReaderCopy.text("A chapter for today. Take a quiet moment to read.",
                                       locale: preference.localeIdentifier)
        content.sound = .default
        let time = DateComponents(hour: preference.hour, minute: preference.minute)
        return UNNotificationRequest(identifier: identifier, content: content,
            trigger: UNCalendarNotificationTrigger(dateMatching: time, repeats: true))
    }

    static func enable(hour: Int, minute: Int = 0, localeIdentifier: String = "en-US") {
        live.schedule(hour: hour, minute: minute, localeIdentifier: localeIdentifier)
    }

    static func disable() {
        live.cancel()
    }

    /// Keep an already-enabled reminder in the same language as the reader.
    /// A language change never opts the user into notifications.
    static func updateLanguage(_ localeIdentifier: String, defaults: UserDefaults = .standard) {
        guard defaults.bool(forKey: "reminderOn") else { return }
        let hour = (defaults.object(forKey: "reminderHour") as? Int) ?? 21
        enable(hour: hour, localeIdentifier: localeIdentifier)
    }
}
