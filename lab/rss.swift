func rss() -> Int {
    let status = try! String(contentsOfFile: "/proc/self/status", encoding: .utf8)
    return Int(status.split(separator: "\n").first { $0.hasPrefix("VmRSS:") }!.split(whereSeparator: { $0.isWhitespace })[1])!
}
func stream(_ groups: Int, _ n: Int, _ visible: Int, _ policy: String) {
    let sink = GPUIDisplaySink()
    let res = GPUIMirrorResources()
    let root = CALayer()
    var kept: [CGImage] = []
    var visibleTimes = [UInt64]()
    var prepareTimes = [UInt64]()
    var uploaded = 0
    var series = [Int]()
    var images = [Int]()
    for group in 0 ..< groups {
        res.beginFrame()
        var source = (0 ..< n).map { _ in CGImage(512,512) }
        let t0 = DispatchTime.now().uptimeNanoseconds
        for image in source { res.prepare(image) }
        Counter.wait(until: (group + 1) * n)
        let t1 = DispatchTime.now().uptimeNanoseconds
        let live = Array(policy == "first" ? source.prefix(visible) : source.suffix(visible))
        if policy == "hold" { kept += source }
        source.removeAll()
        let t2 = DispatchTime.now().uptimeNanoseconds
        for image in live { precondition(res.picture(image, in: root) != nil) }
        res.register(in: sink)
        let t3 = DispatchTime.now().uptimeNanoseconds
        prepareTimes.append(t1 - t0)
        visibleTimes.append(t3 - t2)
        precondition(sink.uploads.count == visible)
        for (i,image) in live.enumerated() {
            precondition(res.picture(image, in: root)!.resource == sink.uploads[i].resource)
            precondition(sink.uploads[i].bgra.count == 1048576 && sink.uploads[i].bgra.first == 0)
        }
        uploaded += sink.uploads.count
        res.release(in: sink)
        sink.uploads.removeAll()
        for _ in 0 ..< 3 {
            res.beginFrame()
            res.register(in: sink)
            res.release(in: sink)
        }
        images.append(res.imageCount)
        series.append(rss())
    }
    precondition(Counter.finished == n * groups)
    precondition(uploaded == visible * groups)
    withExtendedLifetime(kept) {
        if policy == "hold" { precondition(kept.count == n * groups) }
        print("uploads",uploaded,"conversions",Counter.finished,"held",images.last!,"max_held",images.max()!,"idle",series.last!,"prepare_us",prepareTimes.reduce(0,+)/1000,"visible_us",visibleTimes.reduce(0,+)/1000,"worst_visible_us",visibleTimes.max()!/1000)
    }
}
if CommandLine.arguments.count > 1 {
    let args = CommandLine.arguments
    stream(Int(args[1])!, Int(args[2])!,Int(args[3])!,args[4])
} else {
    XCTMain([testCase([
        ("budget",ProbeTests.testPreparedImagesReleaseGoneSourcesAndPreserveVisibleOnes),
        ("expiration",ProbeTests.testPreparedImagePromotedBeforeConversionKeepsItsSource)
    ])])
}
