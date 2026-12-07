// harfiyen.service: two macOS Services menu entries that restore Turkish letters in the selected text.
//
// 1. "restore": the app hands over the selection as rich text (RTFD or RTF) when it has it; only the letters that
//    change are replaced inside that rich text, so fonts, bold, sizes, lists and pictures stay as they were.
//    Plain-text apps get plain text back. Shown only where the app offers its selection to Services.
// 2. "restoreSelection": takes nothing from the app, so it is in the Services menu of every app; it copies and
//    pastes by keyboard instead (selection.swift). For apps where the first entry does not show up.
//
// Built by extras/macos/make_service.py from the Swift files in this folder. Command line (tests, no Services):
//     harfiyen --text "cok guzel"            prints the restored text
//     harfiyen --rtf in.rtf out.rtf          restores an RTF file, keeping its formatting
import AppKit

final class Provider: NSObject {
    let engine: Engine
    var idle: Timer?
    init(engine: Engine) { self.engine = engine }

    // Both are named in Info.plist (NSMessage).
    @objc func restore(_ pboard: NSPasteboard, userData: String, error: AutoreleasingUnsafeMutablePointer<NSString>) {
        defer { quitWhenIdle() }
        if restoreContents(of: pboard, with: engine) == .unreadable { error.pointee = "harfiyen: metin okunamadı" as NSString }
    }

    @objc func restoreSelection(_ pboard: NSPasteboard, userData: String, error: AutoreleasingUnsafeMutablePointer<NSString>) {
        quitWhenIdle()
        guard mayPressKeys(ask: true) else {
            error.pointee = "harfiyen: Erişilebilirlik izni gerekli (Sistem Ayarları > Gizlilik ve Güvenlik > Erişilebilirlik)" as NSString
            return
        }
        DispatchQueue.main.async {               // after this request is answered: see fixSelection
            fixSelection(with: self.engine)
            self.quitWhenIdle()
        }
    }

    /// The system starts the service when it is asked for; it leaves again after a minute without work.
    func quitWhenIdle() {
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
if args.count == 3 && args[1] == "--text" {
    print(engine.restore(args[2]) ?? "")
    exit(0)
}
if args.count == 4 && args[1] == "--rtf" {
    guard let d = FileManager.default.contents(atPath: args[2]), let rich = NSAttributedString(rtf: d, documentAttributes: nil),
          let r = restored(rich, with: engine),
          let back = r.rtf(from: NSRange(location: 0, length: r.length), documentAttributes: [.documentType: NSAttributedString.DocumentType.rtf]) else { exit(1) }
    FileManager.default.createFile(atPath: args[3], contents: back)
    exit(0)
}

let app = NSApplication.shared
app.setActivationPolicy(.prohibited)             // no Dock icon, no window, never in front
let provider = Provider(engine: engine)
let port = (Bundle.main.object(forInfoDictionaryKey: "HarfiyenPortName") as? String) ?? "harfiyen"
NSRegisterServicesProvider(provider, port)
provider.quitWhenIdle()
app.run()
