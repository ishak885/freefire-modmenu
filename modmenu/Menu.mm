// FreeFire TH 1.135.1 — standalone overlay menu (iOS, Unity IL2CPP).
// Pattern: own UIWindow above the game window + own MTKView + ImGui/Metal.
// No game-render hook needed; game keeps rendering underneath untouched.
// Stealth notes: neutral dylib name (FFRender.dylib), stripped symbols,
// no ImGui/MOD strings in the binary beyond menu labels. IL2CPP feature
// wiring (ESP/aimbot) reads classes by name at runtime — see offsets.json.

#import <UIKit/UIKit.h>
#import <Metal/Metal.h>
#import <MetalKit/MetalKit.h>
#import <QuartzCore/QuartzCore.h>
#import "imgui.h"
#import "imgui_impl_metal.h"

struct Toggles {
    bool esp = false, aimbot = false, noRecoil = false, headshot = false, chams = false;
    float fov = 90.f, smooth = 6.f;
};
static Toggles g_t;
static bool g_open = true;

@interface OverlayVC : UIViewController <MTKViewDelegate>
@property (nonatomic, strong) MTKView* view;
@property (nonatomic, strong) id<MTLDevice> device;
@property (nonatomic, strong) id<MTLCommandQueue> queue;
@end

@implementation OverlayVC
- (void)viewDidLoad {
    [super viewDidLoad];
    self.device = MTLCreateSystemDefaultDevice();
    self.queue = [self.device newCommandQueue];
    MTKView* v = [[MTKView alloc] initWithFrame:self.view.bounds device:self.device];
    v.delegate = self;
    v.clearColor = MTLClearColorMake(0, 0, 0, 0);
    v.framebufferOnly = NO;
    self.view = v;
    [self.view addSubview:v];
    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    ImGuiIO& io = ImGui::GetIO();
    io.IniFilename = nullptr;
    ImGui::StyleColorsDark();
    ImGui_ImplMetal_Init(self.device);
}
- (void)drawInMTKView:(MTKView*)view {
    ImGuiIO& io = ImGui::GetIO();
    io.DisplaySize = {(float)view.bounds.size.width, (float)view.bounds.size.height};
    id<CAMetalDrawable> drawable = view.currentDrawable;
    if (!drawable) return;
    id<MTLCommandBuffer> cmd = [self.queue commandBuffer];
    MTLRenderPassDescriptor* pass = view.currentRenderPassDescriptor;
    if (!pass) return;
    id<MTLRenderCommandEncoder> enc = [cmd renderCommandEncoderWithDescriptor:pass];
    [enc endEncoding];
    // (pass reopened by ImGui backend below)
    ImGui_ImplMetal_NewFrame(pass);
    ImGui::NewFrame();
    if (g_open) {
        ImGui::SetNextWindowPos(ImVec2(20, 80), ImGuiCond_FirstUseEver);
        ImGui::Begin("Free Fire TH 1.135.1", &g_open);
        ImGui::Checkbox("ESP / Chams", &g_t.esp);
        ImGui::Checkbox("Aimbot (head)", &g_t.aimbot);
        if (g_t.aimbot) {
            ImGui::SliderFloat("FOV", &g_t.fov, 30.f, 360.f);
            ImGui::SliderFloat("Smooth", &g_t.smooth, 1.f, 20.f);
        }
        ImGui::Checkbox("No Recoil", &g_t.noRecoil);
        ImGui::Checkbox("Headshot+", &g_t.headshot);
        ImGui::Checkbox("Chams", &g_t.chams);
        ImGui::End();
    }
    ImGui::Render();
    ImGui_ImplMetal_RenderDrawData(ImGui::GetDrawData(), cmd, pass);
    [cmd presentDrawable:drawable];
    [cmd commit];
}
- (void)mtkView:(MTKView*)view drawableSizeWillChange:(CGSize)size {}
@end

// Touch passthrough: hits outside ImGui controls fall through to the game.
@interface PassView : UIView
@end
@implementation PassView
- (UIView*)hitTest:(CGPoint)point withEvent:(UIEvent*)event {
    UIView* hit = [super hitTest:point withEvent:event];
    return (hit == self) ? nil : hit;
}
@end

static void InstallOverlay(void) {
    UIWindow* gameWin = nil;
    for (UIScene* s in UIApplication.sharedApplication.connectedScenes) {
        if (s.activationState == UISceneActivationStateForegroundActive &&
            [s isKindOfClass:UIWindowScene.class]) {
            for (UIWindow* w in ((UIWindowScene*)s).windows)
                if (w.isKeyWindow) gameWin = w;
        }
    }
    if (!gameWin) return;
    UIWindow* win = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    win.windowLevel = UIWindowLevelStatusBar + 10;
    win.backgroundColor = UIColor.clearColor;
    OverlayVC* vc = [[OverlayVC alloc] init];
    vc.view.backgroundColor = UIColor.clearColor;
    // swap root view class to passthrough view, keeping MTKView subview
    UIView* inner = vc.view.subviews.firstObject;
    PassView* pv = [[PassView alloc] initWithFrame:vc.view.bounds];
    pv.backgroundColor = UIColor.clearColor;
    if (inner) [pv addSubview:inner];
    vc.view = pv;
    win.rootViewController = vc;
    win.hidden = NO;
    // keep alive
    static UIWindow* keep;
    keep = win;
    (void)keep;
}

__attribute__((constructor)) static void Init(void) {
    // small delay so Unity/Metal bring-up finishes first
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(2.0 * NSEC_PER_SEC)),
                   dispatch_get_main_queue(), ^{
        InstallOverlay();
    });
}
