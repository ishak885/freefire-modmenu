// FreeFire TH 1.135.1 — UIKit overlay panel (no Metal/ImGui dependency).
// Own UIWindow above the game window; touches pass through outside the panel.
// Feature toggles write globals read by the IL2CPP feature layer (offsets.json).

#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>

struct Toggles { bool esp=false, aimbot=false, noRecoil=false, headshot=false, chams=false; float fov=90, smooth=6; };
static Toggles g_t;

@interface PassView : UIView @end
@implementation PassView
- (UIView*)hitTest:(CGPoint)point withEvent:(UIEvent*)event {
    UIView* hit = [super hitTest:point withEvent:event];
    return (hit == self) ? nil : hit;
}
@end

@interface PanelHelper : NSObject
@property (nonatomic, strong) UIWindow* win;
@property (nonatomic, strong) UIView* panel;
@property (nonatomic, strong) UIButton* fab;
@end

@implementation PanelHelper

- (void)build {
    self.win = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    self.win.windowLevel = UIWindowLevelAlert + 100;
    self.win.backgroundColor = UIColor.clearColor;
    PassView* root = [[PassView alloc] initWithFrame:self.win.bounds];
    root.backgroundColor = UIColor.clearColor;
    self.win.rootViewController = [[UIViewController alloc] init];
    self.win.rootViewController.view = root;

    // floating reopen button
    self.fab = [UIButton buttonWithType:UIButtonTypeSystem];
    self.fab.frame = CGRectMake(16, 120, 52, 52);
    self.fab.layer.cornerRadius = 26;
    self.fab.backgroundColor = [UIColor colorWithRed:0.85 green:0.25 blue:0.2 alpha:0.95];
    [self.fab setTitle:@"FF" forState:UIControlStateNormal];
    [self.fab setTitleColor:UIColor.whiteColor forState:UIControlStateNormal];
    self.fab.titleLabel.font = [UIFont boldSystemFontOfSize:18];
    [self.fab addTarget:self action:@selector(togglePanel) forControlEvents:UIControlEventTouchUpInside];
    [root addSubview:self.fab];

    // panel
    UIView* p = [[UIView alloc] initWithFrame:CGRectMake(20, 190, 300, 330)];
    p.backgroundColor = [UIColor colorWithRed:0.08 green:0.08 blue:0.12 alpha:0.96];
    p.layer.cornerRadius = 14;
    p.layer.borderWidth = 1.5;
    p.layer.borderColor = [UIColor colorWithRed:0.85 green:0.25 blue:0.2 alpha:1].CGColor;
    [root addSubview:p];
    self.panel = p;

    UILabel* title = [[UILabel alloc] initWithFrame:CGRectMake(16, 12, 268, 24)];
    title.text = @"Free Fire TH 1.135.1";
    title.textColor = UIColor.whiteColor;
    title.font = [UIFont boldSystemFontOfSize:17];
    [p addSubview:title];

    NSArray* rows = @[@"ESP / Chams", @"Aimbot (head)", @"No Recoil", @"Headshot+", @"Chams"];
    SEL sels[5] = {@selector(swESP:), @selector(swAimbot:), @selector(swRecoil:), @selector(swHeadshot:), @selector(swChams:)};
    for (int i = 0; i < 5; i++) {
        UILabel* lb = [[UILabel alloc] initWithFrame:CGRectMake(16, 52 + i * 42, 180, 28)];
        lb.text = rows[i]; lb.textColor = UIColor.whiteColor; lb.font = [UIFont systemFontOfSize:15];
        [p addSubview:lb];
        UISwitch* sw = [[UISwitch alloc] initWithFrame:CGRectMake(230, 50 + i * 42, 51, 31)];
        sw.onTintColor = [UIColor colorWithRed:0.85 green:0.25 blue:0.2 alpha:1];
        [sw addTarget:self action:sels[i] forControlEvents:UIControlEventValueChanged];
        [p addSubview:sw];
    }
    UILabel* note = [[UILabel alloc] initWithFrame:CGRectMake(16, 272, 268, 44)];
    note.text = @"Aimbot FOV/smooth + IL2CPP hooks:\nnext layer (offsets.json)";
    note.textColor = [UIColor grayColor];
    note.font = [UIFont systemFontOfSize:12];
    note.numberOfLines = 2;
    [p addSubview:note];

    // drag to move panel
    UIPanGestureRecognizer* pan = [[UIPanGestureRecognizer alloc] initWithTarget:self action:@selector(drag:)];
    [p addGestureRecognizer:pan];

    self.win.hidden = NO;
}
- (void)togglePanel { self.panel.hidden = !self.panel.hidden; }
- (void)drag:(UIPanGestureRecognizer*)g {
    CGPoint t = [g translationInView:self.win];
    CGRect f = self.panel.frame;
    f.origin.x += t.x; f.origin.y += t.y;
    self.panel.frame = f;
    [g setTranslation:CGPointZero inView:self.win];
}
- (void)swESP:(UISwitch*)s { g_t.esp = s.on; }
- (void)swAimbot:(UISwitch*)s { g_t.aimbot = s.on; }
- (void)swRecoil:(UISwitch*)s { g_t.noRecoil = s.on; }
- (void)swHeadshot:(UISwitch*)s { g_t.headshot = s.on; }
- (void)swChams:(UISwitch*)s { g_t.chams = s.on; }
@end

static PanelHelper* g_helper;

static void TryInstall(int attempt) {
    // wait until a foreground window scene exists, retry up to ~20s
    UIWindow* found = nil;
    for (UIScene* s in UIApplication.sharedApplication.connectedScenes) {
        if ([s isKindOfClass:UIWindowScene.class]) {
            UIWindowScene* ws = (UIWindowScene*)s;
            if (ws.activationState == UISceneActivationStateForegroundActive && ws.windows.count) { found = ws.windows.firstObject; break; }
        }
    }
    if (!found && attempt < 20) {
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1.0 * NSEC_PER_SEC)),
                       dispatch_get_main_queue(), ^{ TryInstall(attempt + 1); });
        return;
    }
    if (!g_helper) g_helper = [[PanelHelper alloc] init];
    [g_helper build];
}

__attribute__((constructor)) static void Init(void) {
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1.5 * NSEC_PER_SEC)),
                   dispatch_get_main_queue(), ^{ TryInstall(0); });
}
