# Keep the resource queue and lifetime code, substituting Linux test doubles
# for Apple graphics and the image conversion itself. Run at repository root.
import os
from pathlib import Path
import subprocess,sys
def main(side):
    f=Path('Sources/LoomUI/GPUIMirrorResources.swift')
    src=f.read_text() if side=='head' else subprocess.check_output(['git','show',os.environ['BASE']+':'+str(f)],text=True)
    s=src[src.index('struct GPUIPictureWork'):src.index('#endif')]
    s=s[:s.index('    private static let sRGB')] + s[s.index('    var asynchronousPixels'):]
    s=s[:s.index('    func contents(')]+s[s.index('    func picture('):]
    s=s[:s.index('    func keep(')]+s[s.index('    private func known('):]
    s=s[:s.index('    private func source(')]+'''    private func source(_ layer: CALayer) -> String { "CALayer" }
'''+s[s.index('    private func entry('):]
    s=s[:s.index('    func path(')]+s[s.index('    private func shown('):]
    s=s[:s.index('    private func raster(')]+'''    private static func convert(_ image: CGImage, resource: GPUIResource) -> GPUIImageUpload? {
        var data = Data(repeating: 85, count: image.width * image.height * 4); data[0] = 0; data[1] = 0; data[2] = 255; data[3] = 255
        Counter.record()
        return GPUIImageUpload(resource: resource, width: image.width, height: image.height, bytesPerRow: image.width * 4, bgra: data)
    }

'''+s[s.index('    private func convertLater('):]
    tests=Path('Tests/LoomUITests/GPUIMirrorTests.swift').read_text()
    tests=tests[tests.index('    func testPreparedImagesRelease'):tests.index('    func testSpareTexturesStay')]
    body=Path(__file__).with_name('fixture.swift').read_text()+s+'''\nfinal class ProbeTests: XCTestCase {
    let root = CALayer()
    let sink = GPUIDisplaySink()
    func image(_ w: Int, _ h: Int) throws -> CGImage { CGImage(w,h) }
'''+tests+'''\n}
'''+Path(__file__).with_name('rss.swift').read_text()
    out=Path(side+'.swift');out.write_text(body)
    subprocess.run(['swiftc','-swift-version','5','-O','-module-name','GPUIProbe',str(out),'-o',side],check=True)
for arg in sys.argv[1:]:main(arg)
