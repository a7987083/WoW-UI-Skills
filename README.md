# WoW-UI-Skills — V1 development

输入一张设计图，由视觉 AI 分析成 layout.json，再由确定性工具生成 TGA、Lua、HTML 和 ZIP。用户不必手动裁剪。当前为固定尺寸配置窗口原型；未进行游戏客户端验证。

## 使用
1. 将 skills/wow-image-to-ui 整个目录交给支持 Agent Skills 的宿主，读取 SKILL.md。
2. 提供一张参考图及目标客户端；已有插件美化还需要原始源码。
3. AI 按示例生成 layout.json。不要把未知控件状态或业务逻辑伪造为已验证。
4. 安装 Python 3.10+ 和 Pillow：python -m pip install -r requirements.txt
5. python skills/wow-image-to-ui/scripts/build.py --image reference.png --layout layout.json --out dist
6. 打开 dist/preview.html，检查 dist/audit.json、dist/<addon>.zip。ZIP 内为独立 UI 演示插件，业务集成另行验证。

测试：python -m unittest discover -s tests -v

V1 支持背景、文本、按钮、输入框、开关和关闭按钮。贴图默认从原图映射区域采样重建，也可从视觉 AI 确认的纯净区域自动裁切或纹理样本平铺重建。支持状态色调变换、Alpha 保留、内容去重。见 references/contract.md；原图含游戏场景时必须由 AI 给出 source_window。sample 仅为色彩近似，不是无损美术还原。未实现自动语义检测模型、滚动列表、九宫格、完整原插件迁移或实机验收。Classic 1.14 需要明确 TOC Interface 值；不宣称兼容。

### 自动布局校正
由视觉 AI 在 layout.json 中补充 normalize.groups，支持行列等距、同类尺寸统一、镜像和单控件居中。示例：skills/wow-image-to-ui/examples/layout-skewed.json。默认最大修正 8 逻辑像素，失败不输出插件；实际布局见 dist/layout.normalized.json，变化见 audit.json。无声明的元素保持不变。不同组不允许共享控件；不是任意约束全局求解器。

### 复杂美术修复
新增 repair 模式，使用视觉 AI 标注的遮挡矩形和干净供体，复制/镜像/平铺修复。保护外边框与未遮挡像素，保持 RGBA。详见 references/contract.md。工具不推断未知像素；需预览检查接缝与残留文字。CI 中额外生成带纹理、边框和遮挡的合成验收案例。

### 图集与九宫格（阶段 4）
使用 examples/layout-atlas.json 示例，atlas 配置开启多页图集，背景和过大贴图保留独立 TGA。atlas.json 记录逻辑资源、物理文件、UV 和像素区域。background_nine_slice / nine_slice 可设置固定边角，窗口 ResizeWindow 仅放大、不自动重排。独立贴图仍为默认，兼容既有测试与素材。Lua 客户端行为尚未实机验证。

### 阶段 4.1A：通用分层静态窗口
复杂面板可使用 `layout_format: layered-v1`，见 `skills/wow-image-to-ui/references/layered.md` 与 `examples/layout-layered.json`。入口仍为 build.py。分层引擎复用正式 TGA、素材和 Atlas 模块，完整不透明底层，不挖空按钮区域；支持父子面板及按钮内图标/文字。输出 resolved manifest、实际 TGA 合成预览及审计报告。暂不生成 hover 等状态；轮廓、字体和四主题实机回归在后续 4.1B–F。旧 flat 格式保持原有功能。
