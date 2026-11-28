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

V1 支持背景、文本、按钮、输入框、开关和关闭按钮。贴图可程序化重建或从已确认的纯净区域裁切。未实现自动语义检测模型、滚动列表、九宫格、完整原插件迁移或实机验收。Classic 1.14 需要明确 TOC Interface 值；不宣称兼容。
