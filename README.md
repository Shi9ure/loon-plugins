# loon-plugins

自动同步上游 [`fmz200/wool_scripts`](https://github.com/fmz200/wool_scripts) 的 Loon `blockAds.plugin`，并自动剔除全部 **哔哩哔哩** 与 **哔哩哔哩漫画** 相关规则、重写、脚本、参数及 MITM 主机名，避免与 `BiliBili.ADBlock.plugin`、`Biliverse.Enhanced.plugin`、`BiliComic_remove_ads.lpx` 冲突。

## Loon 插件订阅地址

```text
https://raw.githubusercontent.com/Shi9ure/loon-plugins/main/blockAds_no_bilibili.plugin
```

## 自动更新机制

- GitHub Actions 每 6 小时自动拉取上游 `blockAds.plugin` 并运行 `scripts/sync_blockads.py`；
- 仅在上游内容实际发生变化时自动提交更新，并附带内置校验（确保无残留 B 站域名/MITM，且不误伤非 B 站规则）。
- 也可在仓库 **Actions → Sync blockAds (No Bilibili) → Run workflow** 手动立即触发同步。
