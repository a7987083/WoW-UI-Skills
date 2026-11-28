---
name: wow-image-to-ui
description: Generate or reskin World of Warcraft addon interfaces from a single design image using TGA textures, normalized layout and Lua. Use for Vanilla 1.12, Turtle WoW or Classic 1.14 UI design and audit.
---

# 单图生成 WoW UI

读取 references/contract.md 和 examples/layout.json。输入图片仅是视觉来源；语义由视觉 AI 识别，不要求用户填写坐标或手工裁剪。
1. 识别窗口边界、静态背景、动态文字、按钮、开关、输入框及其功能，标出不可辨识内容。复杂静态窗口优先读取 references/layered.md，使用 layout_format=layered-v1 表达父子面板、装饰、图标、按钮及文字；禁止把按钮矩形区域从底层挖空。此格式目前仅支持正常状态静态壳，暂不使用未实现的动态控件、自动校正或九宫格字段。现有插件先审查源码、事件、SavedVariables 和回调；不要擅改业务逻辑。
2. 生成 layout.json。明确语义对齐组后使用 normalize.groups（row/column/mirror_x/mirror_y/center_x/center_y）；默认 max_delta=8 逻辑像素，按需给出 gap。同类控件用 equal_size=true；不同类型行列用 false。保持有意不对称，禁止根据近邻自动合并；组必须互斥。保留 align_group 作为额外严格校验。输出 layout.normalized.json 与 audit.json 的 before/after，超限或约束冲突时停止并调整识别。复杂元素如滚动列表不能静默降级，标记阻塞。
3. 必须确定 source_window（原图内实际窗口边界）。为 background_art 及每个非文字控件选择素材策略：crop（干净原图区域，保留像素）、tile（干净纹理样本，重复铺设重建）或 sample（仅从图像采样颜色并重建，近似还原）。crop/tile 必须提供 rect 和 clean=true，由视觉分析确认；禁止把带动态文字或游戏场景的截图固化到素材。工具自动裁切、重建状态并按内容去重，用户不需要手工切图。复杂装饰优先使用 repair：识别必须清除的文字/控件矩形（mask）、选择确认为干净的 donor 区域，按 copy/mirror_x/mirror_y/tile 修复，protect_border 保护装饰边框。禁止 donor 与任一遮挡区域相交；只修改 mask 内像素，默认不扩大遮挡范围。视觉 AI 负责标注，用户不必裁剪。没有可靠 donor 时记录未还原，不得声称无损或用虚构像素冒充原图。
4. 可选 atlas={max_size:512,gutter:2} 自动合并重复素材后的控件图集（边缘像素扩展，背景/超限图保持独立）。明确可拉伸边框后使用 background_nine_slice 或控件 nine_slice=[left,top,right,bottom]，边角保持固定；未确认装饰切线时禁止盲切。现有固定尺寸布局不随窗口自动重排。运行 scripts/build.py（命令详见 README），检查 audit.json、atlas.json。打开真实导出贴图组成的 preview.html，与参考图比对。检查中文显示、文字截断、视觉对齐、鼠标状态。
5. 生成的 Lua 是演示层；绑定原插件回调需读真实源码。禁止凭截图生成并声称原业务功能已完成。
6. 1.12 优先；1.14 必须传入具体 Interface 值并核对目标 API。未执行实机测试不得声称可用或兼容。失败立即停止交付，记录阻塞。
