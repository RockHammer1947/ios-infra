# Google Play feature graphic — English v1

## 后续新增 Android 截图（本地4，尚未上传）

7张真实Android运行画面已排版为1080×1920、24-bit RGB无alpha，目录`Screenshots/en-US/v4/`。来源为不可变AAB4派生的R8验证APK、庄子独立16KB模拟器，不是iPhone截图。`manifest.json`保存原AppScreen导出及最终文件SHA-256、像素不变验证和包身份；完整测试／文案／复现步骤见`docs/content/zhuangzi-android-local-qa-2026-11-07.md`。

可上传ZIP：`artifacts/appscreen/zhuangzi-android-v4-en-rgb.zip`。不要使用保留alpha通道的AppScreen原始ZIP或把置顶图填入手机截图字段。既有图标／置顶图不变；所有新截图都在Artwork运行资源排除范围内，未打入app。

Final upload asset: `feature-graphic-en-US-v1.png` — **1024 × 500, 24-bit RGB PNG, no alpha**. Prepared locally; not uploaded or saved in Play Console. This is a promotional illustration, **not an Android app screenshot**, and does not replace the required screenshots. It does not change the approved B app icon or the installed apps.

The three visible lines match the approved app name and subtitle. Visual review confirmed spelling, legibility at final size, unclipped text and no invented UI, store badge, price or ranking. The bird/fish illustration extends the approved black-and-gold Kun/Peng theme onto a dark green editorial background; it is not a second logo proposal. Its contrast with the restrained type follows imagegen/huashu-gpt-image's reference-led composition and whitespace approach. Chinese prompt guidance was used, but the **asset text is English** for the approved first-release market.

Google's [current preview-asset guidance](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en), checked 2026-11-07, requires a 1024 × 500 JPEG or 24-bit PNG without alpha for this placement. It separately requires actual app screenshots; the local iPhone screenshots have not been relabeled for Android.

## Provenance and prompt

Generated with the built-in `imagegen` tool, not a paid CLI/API fallback. Reference: `../Brand/Concepts/b-kun-peng.png`. The reference is unmodified. Generated original retained at `Sources/feature-graphic-en-US-v1-source.png`; the original tool output is also retained under the current thread's `$CODEX_HOME/generated_images/` directory. Source/final/reference hashes and optional alt text are in `feature-graphic-en-US-v1.json`.

Exact prompt:

> 把参考图的黑金鲲鹏意象扩展成《庄子》英文 App 的 Google Play 置顶横幅，不替换原 App Logo。Kenya Hara 的留白，Penguin Clothbound Classics 的金箔书封。横幅比例2.048:1，最终1024×500。近黑墨绿底，右半幅是一段金色羽翼与鱼身向上转化的延展插画，不画圆形徽章，不复制整枚图标。左半幅排版，主标题严格为“Zhuangzi”，小标题严格为“Taoist Stories”，副标题严格为“Read & Listen to Chuang Tzu”。英文衬线主标题，米金字，三行文字与主要插画都留在中央安全区，四周至少留64像素。仅这三句文字。不要手机、界面、蝴蝶、商店徽章、价格、排名、别的品牌名或水印。

Prompt checklist: Chinese instructions; two specific visual references; every clause constrains medium/layout/copy; no pseudo-section headers; shortening by half would lose required composition or text constraints. These visual references are direction, not claims of association with either designer/publisher; neither name is rendered in the asset.

## Mechanical export

```sh
sips -s format png -Z 1024 \
  Products/Zhuangzi/Store/Artwork/GooglePlay/Sources/feature-graphic-en-US-v1-source.png \
  --out Products/Zhuangzi/Store/Artwork/GooglePlay/feature-graphic-en-US-v1.png
sips -g pixelWidth -g pixelHeight -g hasAlpha -g space \
  Products/Zhuangzi/Store/Artwork/GooglePlay/feature-graphic-en-US-v1.png
```

The generated source is 1794×876, not the requested final dimensions. Proportional long-edge downsampling rounds its height to 500 pixels, producing exactly 1024×500; no manual stretching/cropping or layout alteration is needed. The aspect-ratio rounding is under 0.003%. An initial metadata assertion incorrectly required the source and target integer ratios to be identical; final validation checks the required output dimensions and proportional rounded height instead. No image editing was performed with Python. Only the final PNG belongs in Play's **Feature graphic** upload field. Do not upload the source, JSON, README or this file as phone screenshots, and do not add the Artwork folder to app runtime resources.
