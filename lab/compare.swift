import AppKit
import Metal

struct GPUIResource {}
struct GPUIImageUpload {
    let resource: GPUIResource
    let width: Int
    let height: Int
    let bytesPerRow: Int
    let bgra: Data
}
enum LoomBitmap {
    public static let bgra = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
}
enum Probe {
    static let deviceColorSpace = CommandLine.arguments.contains("device") ? CGColorSpaceCreateDeviceRGB() : sRGB
    static let frameCount = 60
    private static func drawFrame(_ set: Int, _ frame: Int) -> CGImage? {
        guard let context = CGContext(data: nil, width: 152, height: 152, bitsPerComponent: 8, bytesPerRow: 0, space: deviceColorSpace,
                                      bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) else { return nil }
        let angle = Double(frame) / Double(frameCount) * 2 * .pi
        context.translateBy(x: 76, y: 76)
        context.rotate(by: sin(angle) * 0.4)
        let hue = CGFloat(set) / 12
        context.setFillColor(NSColor(hue: hue, saturation: 0.7, brightness: 0.95, alpha: 1).cgColor)
        context.fillEllipse(in: CGRect(x: -58, y: -58 + abs(sin(angle * 2)) * 14, width: 116, height: 104))
        context.setFillColor(CGColor(gray: 0.1, alpha: 1))
        context.fillEllipse(in: CGRect(x: -30, y: 4, width: 14, height: 18))
        context.fillEllipse(in: CGRect(x: 16, y: 4, width: 14, height: 18))
        return context.makeImage()
    }
    static let maximumSide = 8192
    static let maximumPixels = 33_554_432
    private static let sRGB = CGColorSpace(name: CGColorSpace.sRGB) ?? CGColorSpaceCreateDeviceRGB()
    private static func context(_ width: Int, _ height: Int) -> CGContext? {
        CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: sRGB,
                  bitmapInfo: LoomBitmap.bgra)
    }

    private static func stored(_ image: CGImage) -> Data? {
        guard image.bitsPerComponent == 8, image.bitsPerPixel == 32, image.bitmapInfo.rawValue == LoomBitmap.bgra,
              image.decode == nil, !image.isMask, image.colorSpace == sRGB,
              max(image.width, image.height) <= maximumSide, image.width * image.height <= maximumPixels,
              let data = image.dataProvider?.data as Data?, data.count == image.bytesPerRow * image.height else { return nil }
        return data
    }

    private static func convert(_ image: CGImage, resource: GPUIResource) -> GPUIImageUpload? {
        if let data = stored(image) {
            return GPUIImageUpload(resource: resource, width: image.width, height: image.height, bytesPerRow: image.bytesPerRow, bgra: data)
        }
        let scale = min(1, CGFloat(maximumSide) / CGFloat(max(image.width, image.height)),
                        (CGFloat(maximumPixels) / (CGFloat(image.width) * CGFloat(image.height))).squareRoot())
        let width = max(1, Int(CGFloat(image.width) * scale))
        let height = max(1, Int(CGFloat(image.height) * scale))
        guard let context = context(width, height) else { return nil }
        context.interpolationQuality = scale < 1 ? .high : .none
        context.setBlendMode(.copy)
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        guard let data = context.makeImage()?.dataProvider?.data as Data?, data.count >= width * height * 4 else { return nil }
        return GPUIImageUpload(resource: resource, width: width, height: height, bytesPerRow: width * 4, bgra: data.prefix(width * height * 4))
    }

    static func run() {
        let images = (0..<12).flatMap { set in (0..<frameCount).map { drawFrame(set, $0)! } }
        let sizes = Set(images.map { $0.bytesPerRow })
        precondition(sizes.count == 1 && images.allSatisfy { $0.width == images[0].width && $0.height == images[0].height })
        var distinct: [Data: Int] = [:]
        var canonical: [Int] = []
        var direct = 0
        for (index, image) in images.enumerated() {
            autoreleasepool {
                if stored(image) != nil { direct += 1 }
                let upload = convert(image, resource: GPUIResource())!
                let bytes = upload.bgra
                precondition(bytes.count == upload.bytesPerRow * upload.height)
                if let original = distinct[bytes] {
                    let check = convert(images[original], resource: GPUIResource())!
                    precondition(check.width == upload.width && check.height == upload.height && check.bytesPerRow == upload.bytesPerRow && check.bgra == bytes)
                    canonical.append(original)
                } else {
                    distinct[bytes] = index
                    canonical.append(index)
                }
            }
        }
        let count = images.count
        print("images", count, "direct", direct, "unique", distinct.count, "stride", images[0].bytesPerRow)
        print("mapping", canonical)
        distinct.removeAll()
        for compare in [false, true, true, false] {
            var samples: [UInt64] = []
            var checksum = 0
            for index in 0..<(count * 3) {
                let id = index % count
                let t = DispatchTime.now().uptimeNanoseconds
                autoreleasepool {
                    let data = convert(images[id], resource: GPUIResource())!.bgra
                    checksum += data.count
                    if compare && canonical[id] != id {
                        let other = convert(images[canonical[id]], resource: GPUIResource())!.bgra
                        precondition(other == data)
                        checksum += 1
                    }
                }
                samples.append(DispatchTime.now().uptimeNanoseconds - t)
            }
            samples.sort()
            print("extra comparison",compare,"p50 ns",samples[samples.count/2],"p95 ns",samples[samples.count*95/100],"checksum",checksum)
        }
    }
}
print("Metal", MTLCreateSystemDefaultDevice()?.name ?? "unavailable")
Probe.run()
