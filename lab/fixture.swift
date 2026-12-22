import Foundation
import XCTest

enum GPUIPictureNames {
    typealias Name = Int
    static func of(_ image: CGImage) -> Int? { image.name }
}
final class CGImage {
    let width: Int
    let height: Int
    let name: Int?
    let bytesPerRow: Int
    let storage: Data
    let alphaInfo = Alpha.premultipliedLast
    let isMask = false
    init(_ width: Int, _ height: Int, stride: Int? = nil, name: Int? = nil) {
        self.width = width
        self.height = height
        self.name = name
        bytesPerRow = stride ?? (width * 4)
        storage = Data(repeating: 71, count: bytesPerRow * height)
    }
}
enum Alpha { case none, noneSkipFirst, noneSkipLast, premultipliedLast }
class CALayer {}
struct GPUIResource: Equatable {
    var handle: UInt64
    var generation: UInt64 = 0
}
struct GPUIImageUpload {
    let resource: GPUIResource
    let width: Int
    let height: Int
    let bytesPerRow: Int
    let bgra: Data
}
func CACurrentMediaTime() -> Double { Date().timeIntervalSince1970 }
enum GPUIFrameLog { static let enabled = false }
final class GPUIText { var glyphs = [GPUIGlyph]() }
final class GPUIGlyph { var reusable = false; var resource = GPUIResource(handle: 0) }
struct GPUIPathCommand {}
final class GPUIDisplaySink {
    var uploads = [GPUIImageUpload]()
    var released = [GPUIResource]()
    func register(_ v: GPUIImageUpload) { uploads.append(v) }
    func register(path: GPUIResource, commands: [GPUIPathCommand]) {}
    func register(text: GPUIText, as: GPUIResource) {}
    func register(glyph: GPUIGlyph) {}
    func release(image: GPUIResource) { released.append(image) }
    func release(path: GPUIResource) {}
    func release(text: GPUIResource) {}
    func release(glyph: GPUIResource) {}
}
enum Counter {
    static let lock = NSCondition()
    static var finished = 0
    static func record() {
        lock.lock()
        finished += 1
        lock.broadcast()
        lock.unlock()
    }
    static func wait(until end: Int) {
        lock.lock()
        while finished < end { lock.wait() }
        lock.unlock()
    }
}
func autoreleasepool<T>(_ f: () throws -> T) rethrows -> T { try f() }
