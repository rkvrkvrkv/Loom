from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    src = p.read_text()
    if src.count(old) != 1:
        raise ValueError(f"{path}: expected one anchor {old!r}, found {src.count(old)}")
    p.write_text(src.replace(old, new))

cache = 'Devkit/gpui/src/v2/paint/cache.rs'
edit(cache, '    child_seen: Map<u64, u64>,', '''    child_seen: Map<u64, u64>,
    pub(in crate::v2) counts: [usize; 9],''')
edit(cache, '        let count = 1 + masked as usize;', '''        self.counts[masked as usize] += 1;
        let count = 1 + masked as usize;''')
edit(cache, '        if let Some((_, layer)) = old {', '''        if let Some((_, layer)) = old {
            self.counts[2 + masked as usize] += 1;
            self.counts[4] += count * texture_bytes(size);''')
edit(cache, '        let mut hash = Fast::default();', '''        self.counts[5] += 1;
        let mut hash = Fast::default();''')
edit(cache, '        repeated && self.layer_bytes + texture_bytes(size) * (1 + masked as usize) <= LAYER_BUDGET', '''        let keep = repeated && self.layer_bytes + texture_bytes(size) * (1 + masked as usize) <= LAYER_BUDGET;
        self.counts[6] += keep as usize;
        keep''')
edit(cache, '            let layer = self.children.pop().unwrap();', '''            let layer = self.children.pop().unwrap();
            self.counts[7] += 1;
            self.counts[8] += Self::layer_size(&layer);''')
edit('Devkit/gpui/src/v2/mod.rs', '        let atlas = surface.resources.atlas_bytes(&surface.renderer);', '''        let atlas = surface.resources.atlas_bytes(&surface.renderer);
        let c = surface.cache.counts;
        eprintln!("GPUI_RUST {id} {atlas} {layers} {spare} {} {} {} {} {} {} {} {} {} {}",
            c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8], surface.cache.rasters);''')
edit('Package.swift', '.target(name: "LoomUI", dependencies: [', '.target(name: "LoomUI", dependencies: ["LoomBenchSupport", ')
swift = 'Sources/LoomUI/GPUIMirrorResources.swift'
edit(swift, '    var textCount: Int { texts.count }', '''    var pressureSample: String {
        let active = images.values.reduce(0) { $0 + $1.bytes }
        let cached = images.values.reduce(0) { $0 + ($1.pixels?.count ?? 0) }
        let pending = prepared.values.reduce(0) { $0 + $1.entry.bytes }
        let inflight = images.values.reduce(0) { $0 + ($1.converting ? $1.bytes : 0) }
        return "\\(frame) \\(active) \\(cached) \\(loopedBytes) \\(prepared.count) \\(pending) \\(inflight)"
    }

    var textCount: Int { texts.count }''')
swift = 'Sources/LoomUI/GPUIFrameLog.swift'
edit(swift, 'import Foundation', 'import Foundation\nimport LoomBenchSupport')
edit(swift, '        guard frames == Self.interval else { return }', '''        if frames % 8 == 0, frames != Self.interval, let surface {
            let footprint = Int(LoomBenchCounters.footprintKB() * 1024)
            _ = LoomGPUIRenderer.call(["statistics", surface])
            let sample = "GPUI_SWIFT \\(surface.uint64Value) \\(footprint) \\(resources.pressureSample) \\(count)\\n"
            FileHandle.standardError.write(Data(sample.utf8))
        }
        guard frames == Self.interval else { return }''')
