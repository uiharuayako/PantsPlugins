# PantsPlugins · 国服 Dalamud 插件仓库

在卫月设置（`/xlsettings`）的「实验性功能 → 自定义插件仓库」中添加以下地址，保存后打开 `/xlplugins` 安装或更新。已订阅的用户可直接刷新插件列表。

```text
https://raw.githubusercontent.com/uiharuayako/PantsPlugins/master/pluginmaster.json
```

| 插件 | 用途 | 上游版本来源 |
| --- | --- | --- |
| [XTeleport](https://github.com/Dragonw233/XTeleport) | 坐标传送与传送点管理。安装器中显示为 `XTeleportOnline`，内部名为 `Teleport`。 | 最新正式 Release |
| [XSkillSpeak](https://github.com/uiharuayako/XSkillSpeak) | 按技能触发聊天命令或原生宏，使用 `/xskillspeak` 打开设置。 | 按发布时间取最新 Release，含预览版 |

GitHub Actions 每 6 小时检查一次上游版本，也可在 Actions 中手动运行 **Build and publish Dalamud plugins**。任一版本更新时，CI 检出两个发布标签，用 .NET 10 和国服 Dalamud 程序集编译。两个 ZIP 都发布成功后，CI 才会更新此订阅。每次发布附有构建所用的上游源码链接。[查看发布记录](https://github.com/uiharuayako/PantsPlugins/releases)
