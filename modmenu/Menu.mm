// FreeFire TH 1.135.1 — mod menu skeleton (iOS, Unity IL2CPP)
// Engine: UnityFramework.framework (arm64), Unity 2018.4.12f1, metadata v31.
// Targets/indices come from decompressed/dump.cs + offsets.json (this build).
// Build: Xcode, iOS arm64 dylib, link ImGui (imgui.mm + imgui_impl_metal.mm),
// inject into UnityFramework load path or load via constructor in a tweak dylib.
// Runtime resolution: il2cpp_domain_get -> il2cpp_class_from_name("Assembly-CSharp", ...)

#import <UIKit/UIKit.h>
#import <Metal/Metal.h>
#import "imgui.h"
#import "imgui_impl_metal.h"

struct FeatureToggles {
    bool esp         = false;  // player boxes/chams
    bool aimbot      = false;  // lock to head bone via WeaponFireComponent path
    bool noRecoil    = false;
    bool headshotBoost = false;
    bool chams       = false;
    float aimFov     = 90.f;
    float aimSmooth  = 6.f;
};
static FeatureToggles g_f;

// Offsets/indexes for THIS build — regenerate with tools/build_final.py after any update.
// TypeDef indices + field/method starts are in offsets.json ("interestingTypes").
// Example anchors found in dump.cs:
//   WeaponFireComponentMelee.OnRealFire  (method name decode hit)
//   SkylerBombAreaSinglePlayerHelper.ApplyAreaDamage
// Resolve classes at runtime by name; never hardcode VAs.
static void* ResolveClass(const char* image, const char* ns, const char* cls) {
    // il2cpp_class_from_name(image, ns, cls) — link against UnityFramework exports.
    (void)image; (void)ns; (void)cls;
    return nullptr; // FILL: wire il2cpp api via dlsym(RTLD_DEFAULT, "il2cpp_class_from_name")
}

static void DrawMenu(id<MTLCommandBuffer> cmd) {
    ImGui::Begin("FreeFire TH 1.135.1 — Mod Menu");
    ImGui::Checkbox("ESP / Chams", &g_f.esp);
    ImGui::Checkbox("Aimbot", &g_f.aimbot);
    if (g_f.aimbot) {
        ImGui::SliderFloat("Aim FOV", &g_f.aimFov, 30.f, 360.f);
        ImGui::SliderFloat("Smooth", &g_f.aimSmooth, 1.f, 20.f);
    }
    ImGui::Checkbox("No Recoil", &g_f.noRecoil);
    ImGui::Checkbox("Headshot Boost", &g_f.headshotBoost);
    ImGui::Checkbox("Chams", &g_f.chams);
    ImGui::End();
    (void)cmd;
}

// Attach point: call from a UIViewController viewDidLoad swizzle or
// __attribute__((constructor)) in the injected dylib. Render loop hooks
// Metal draw callback (MTKView / CADisplayLink) — ImGui Metal backend.
__attribute__((constructor)) static void ModMenuInit() {
    // FILL: dispatch_async main queue -> install MTKView delegate proxy.
    (void)g_f;
}
