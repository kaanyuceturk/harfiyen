// harfiyen.service: a macOS Services menu entry that restores Turkish letters in the selected text of any app
// and keeps the formatting. The app hands over the selection as rich text (RTFD or RTF) when it has it; only the
// letters that change are replaced inside that rich text, so fonts, bold, sizes, lists and pictures stay as they were.
// Plain-text apps get plain text back. The engine is js/harfiyen.js, run in-process with JavaScriptCore: the bundle
// carries its own copy of the two JS files and needs nothing else (no Python, no path to the checkout).
//
// Built by extras/macos/make_service.py. Command line (for tests, no Services involved):
//     harfiyen --text "cok guzel"            prints the restored text
//     harfiyen --rtf in.rtf out.rtf          restores an RTF file, keeping its formatting
import AppKit
import JavaScriptCore

final class Engine {
    private let context: JSContext
    private let restoreFunction: JSValue

    init?(resources: URL) {
        guard let context = JSContext() else { return nil }
        self.context = context
        // JavaScriptCore alone has no atob (browsers and Node do), and the engine unpacks its data with it.
        let atob: @convention(block) (String) -> String = { s in
            guard let d = Data(base64Encoded: s, options: .ignoreUnknownCharacters) else { return "" }
            return String(d.map { Character(UnicodeScalar($0)) })
        }
        context.setObject(atob, forKeyedSubscript: "atob" as NSString)
        for name in ["harfiyen-data.js", "harfiyen.js"] {
            guard let source = try? String(contentsOf: resources.appendingPathComponent(name), encoding: .utf8) else { return nil }
            context.evaluateScript(source)
            if context.exception != nil { return nil }
        }
        guard let f = context.objectForKeyedSubscript("harfiyen")?.objectForKeyedSubscript("restore"), !f.isUndefined else { return nil }
        restoreFunction = f
    }

    func restore(_ text: String) -> String? {
        let r = restoreFunction.call(withArguments: [text])
        if context.exception != nil { context.exception = nil; return nil }
        return r?.isString == true ? r!.toString() : nil
    }
}

/// The same rich text with only the changed letters replaced. nil when the engine failed or changed the length
/// (it never should: every Turkish letter is one UTF-16 unit, like the letter it replaces).
func restored(_ rich: NSAttributedString, with engine: Engine) -> NSAttributedString? {
    let old = rich.string as NSString
    guard let s = engine.restore(rich.string) else { return nil }
    let new = s as NSString
    guard old.length == new.length else { return nil }
    let out = NSMutableAttributedString(attributedString: rich)
    for i in 0..<old.length where old.character(at: i) != new.character(at: i) {
        out.replaceCharacters(in: NSRange(location: i, length: 1), with: new.substring(with: NSRange(location: i, length: 1)))
    }
    return out
}

final class Provider: NSObject {
    let engine: Engine
    var idle: Timer?
    init(engine: Engine) { self.engine = engine }

    // Named in Info.plist (NSMessage = "restore").
    @objc func restore(_ pboard: NSPasteboard, userData: String, error: AutoreleasingUnsafeMutablePointer<NSString>) {
        defer { quitWhenIdle() }
        // Richest form first. Whatever form came in goes back, with plain text beside it.
        if let d = pboard.data(forType: .rtfd), let rich = NSAttributedString(rtfd: d, documentAttributes: nil),
           let r = restored(rich, with: engine),
           let back = r.rtfd(from: NSRange(location: 0, length: r.length), documentAttributes: [.documentType: NSAttributedString.DocumentType.rtfd]) {
            pboard.clearContents()
            pboard.declareTypes([.rtfd, .string], owner: nil)
            pboard.setData(back, forType: .rtfd)
            pboard.setString(r.string, forType: .string)
            return
        }
        if let d = pboard.data(forType: .rtf), let rich = NSAttributedString(rtf: d, documentAttributes: nil),
           let r = restored(rich, with: engine),
           let back = r.rtf(from: NSRange(location: 0, length: r.length), documentAttributes: [.documentType: NSAttributedString.DocumentType.rtf]) {
            pboard.clearContents()
            pboard.declareTypes([.rtf, .string], owner: nil)
            pboard.setData(back, forType: .rtf)
            pboard.setString(r.string, forType: .string)
            return
        }
        if let s = pboard.string(forType: .string), let r = engine.restore(s) {
            pboard.clearContents()
            pboard.declareTypes([.string], owner: nil)
            pboard.setString(r, forType: .string)
            return
        }
        error.pointee = "harfiyen: metin okunamadı" as NSString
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
