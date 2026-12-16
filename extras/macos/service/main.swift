// harfiyen.service: restores Turkish letters in the selected text of any Mac app.
//
// Services menu entry ("restore"): the app hands over the selection as rich text (RTFD or RTF) when it has it; only
// the letters that change are replaced inside that rich text, so fonts, bold, sizes, lists and pictures stay as they
// were. Plain-text apps get plain text back. The system starts the program on demand; it quits after a minute idle.
//
// Started with --stay it keeps running and also listens for a global key, ⌃⌥⌘ and the key that types "-" (selection.swift),
// for apps that show no Services (WhatsApp). Without a selection it takes what was just typed: the paragraph left of the cursor. A log goes to stderr: what happened per key press, never the text.
//
// Built by extras/macos/make_service.py from the Swift files in this folder. Command line (tests, no Services):
//     harfiyen --text "cok guzel"            prints the restored text (a last argument --tidy: with de/da and apostrophes)
//     harfiyen --rtf in.rtf out.rtf          restores an RTF file, keeping its formatting
import AppKit
import Carbon.HIToolbox

let stay = CommandLine.arguments.contains("--stay")

func note(_ s: String) {
    let stamp = ISO8601DateFormatter.string(from: Date(), timeZone: .current, formatOptions: [.withFullDate, .withFullTime])
    FileHandle.standardError.write((stamp + " " + s + "\n").data(using: .utf8)!)
}

final class Provider: NSObject {
    let engine: Engine
    var idle: Timer?
    init(engine: Engine) { self.engine = engine }

    // Named in Info.plist (NSMessage).
    @objc func restore(_ pboard: NSPasteboard, userData: String, error: AutoreleasingUnsafeMutablePointer<NSString>) {
        defer { quitWhenIdle() }
        if restoreContents(of: pboard, with: engine) == .unreadable { error.pointee = "harfiyen: metin okunamadı" as NSString }
    }

    /// The system starts the service when it is asked for; it leaves again after a minute without work (not with --stay).
    func quitWhenIdle() {
        guard !stay else { return }
        idle?.invalidate()
        idle = Timer.scheduledTimer(withTimeInterval: 60, repeats: false) { _ in NSApp.terminate(nil) }
    }
}

func resourcesFolder() -> URL {
    if let r = Bundle.main.resourceURL, FileManager.default.fileExists(atPath: r.appendingPathComponent("harfiyen.js").path) { return r }
    // run straight from the build folder (tests): MacOS/harfiyen -> ../Resources
    return URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Resources")
}

guard let engine = Engine(resources: resourcesFolder()) else {
    FileHandle.standardError.write("harfiyen: the engine files are missing or broken\n".data(using: .utf8)!)
    exit(1)
}

let args = CommandLine.arguments
if args.count >= 3 && args[1] == "--text" {
    print(engine.fix(args[2]) ?? "")
    exit(0)
}
if args.count >= 4 && args[1] == "--rtf" {
    guard let d = FileManager.default.contents(atPath: args[2]), let rich = NSAttributedString(rtf: d, documentAttributes: nil),
          let r = restored(rich, with: engine),
          let back = r.rtf(from: NSRange(location: 0, length: r.length), documentAttributes: [.documentType: NSAttributedString.DocumentType.rtf]) else { exit(1) }
    FileManager.default.createFile(atPath: args[3], contents: back)
    exit(0)
}

if args.count >= 3 && args[1] == "--edits" {        // tests: the single replacements, and whether the automatic mode would leave the text alone
    let e = engine.edits(args[2])
    print(engine.looksForeign(args[2]) ? "foreign" : "turkish", e.map { "\($0.old)>\($0.new)" }.reversed().joined(separator: " "))
    print(applying(e, to: args[2]), applying(inverse(e), to: applying(e, to: args[2])) == args[2], lastSentenceStart(args[2] as NSString), separator: " | ")
    exit(0)
}

let app = NSApplication.shared
app.setActivationPolicy(stay ? .accessory : .prohibited)      // no Dock icon, no window; with --stay a menu bar sign
var menu: Menu?
let provider = Provider(engine: engine)
let port = (Bundle.main.object(forInfoDictionaryKey: "HarfiyenPortName") as? String) ?? "harfiyen"
NSRegisterServicesProvider(provider, port)
if stay {
    let key = keyCode(for: "-", fallback: CGKeyCode(kVK_ANSI_Minus))
    let ok = registerHotKey(keyCode: key, modifiers: UInt32(controlKey | optionKey | cmdKey))
    note("started; key ⌃⌥⌘- (key code \(key)) " + (ok ? "registered" : "NOT registered (taken by another app?)") + "; may press keys: \(mayPressKeys(ask: true))")
    hotKeyAction = {
        let front = NSWorkspace.shared.frontmostApplication?.bundleIdentifier ?? "?"
        guard mayPressKeys(ask: false) else { NSSound.beep(); note("key in \(front): no Accessibility permission"); return }
        note("key in \(front): " + fixSelection(with: engine))
    }
    let watcher = Watcher(engine: engine)
    let sign = Menu(watcher, engine)
    menu = sign
    watcher.changed = { sign.refresh() }
    func listen() {                              // the permission can come later
        if watcher.start() { sign.refresh(); note("listening for sentence ends and right ⌥; automatic in: " + Watcher.autoApps.joined(separator: " ")) }
        else { DispatchQueue.main.asyncAfter(deadline: .now() + 3) { listen() } }
    }
    listen()
}
provider.quitWhenIdle()
app.run()
