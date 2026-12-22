import Foundation
import LoomCore
import LoomBenchScenes

// Replay only state transitions in the portable engine. No renderer or Arena score.
final class Replay: SceneStage {
    var data: SeededData
    let rt: LoomRuntime
    init(_ sc: Scenario, _ doc: Document) {
        var seed = SeededData(seed: sc.seed)
        let state = sc.state(&seed)
        data = seed
        rt = LoomRuntime(document: doc, initialState: state, trust: .app)
        _ = rt.flush()
        for list in rt.lazyForEaches {
            let fromEnd = sc.name.hasPrefix("chat-") || sc.name == "voice-playback"
            let start = fromEnd ? max(0, list.rowCount - 40) : 0
            let end = fromEnd ? list.rowCount : min(list.rowCount, sc.name == "chatlist-live" ? 180 : 72)
            for i in start..<end { _ = rt.realize(list, row: i) }
        }
        _ = rt.flush()
    }
    func set(_ slot: String, _ value: Value, animation: Double) {
        if animation > 0 { rt.set(slot, value, animation: animation) } else { rt.set(slot, value) }
    }
    func apply(_ slot: String, _ operations: [LoomListOp], animation: Double) {
        if animation > 0 { rt.animateNextFlush(animation) }
        _ = rt.applyListOps(slot, operations)
    }
    func count(_ slot: String) -> Int { rt.value(of: slot)?.asList?.count ?? 0 }
    func wheel(_ dy: Double, dx: Double, phase: Int64, at point: CGPoint) {}
    func hover(at point: CGPoint) {}
    func press(at point: CGPoint) {}
    func drag(to point: CGPoint) {}
    func beginResize() {}
    func resize(to size: CGSize) {}
    func switchTheme(dark: Bool) {}
    func digest() -> UInt64 {
        var h: UInt64 = 0
        func visit(_ node: Element) {
            h = h &* 131 &+ UInt64(truncatingIfNeeded: node.node)
            if node.kind == .text {
                for b in node.style.text.utf8 { h = h &* 131 &+ UInt64(b) }
            }
            for c in node.children { visit(c) }
        }
        visit(rt.root)
        return h
    }
}
for name in CommandLine.arguments.dropFirst() {
    let sc = try Scenario.named(name)
    let doc = try sc.document()
    var times = [UInt64]()
    var tails = [UInt64]()
    var rows = 0, evals = 0
    var checks = [UInt64]()
    for trial in 0...6 {
        let run = Replay(sc, doc)
        var frames: [UInt64] = []
        frames.reserveCapacity(240)
        let t0 = DispatchTime.now().uptimeNanoseconds
        var last = t0
        for frame in 0..<240 {
            sc.step(run, frame)
            _ = run.rt.flush()
            let now = DispatchTime.now().uptimeNanoseconds
            frames.append(now - last)
            last = now
        }
        let dt = DispatchTime.now().uptimeNanoseconds - t0
        if trial != 0 {
            times.append(dt)
            tails.append(frames.sorted()[227])
        }
        let digest = run.digest()
        checks.append(digest)
        rows = run.rt.stats.rowUpdates
        evals = run.rt.stats.evaluations
    }
    print(name, times.sorted()[times.count/2], rows, evals, checks[0], Set(checks).count, times.map(String.init).joined(separator: ","), tails.map(String.init).joined(separator: ","))
}
