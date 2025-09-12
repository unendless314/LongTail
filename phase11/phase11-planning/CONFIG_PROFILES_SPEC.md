# CONFIG_PROFILES_SPEC — Profile / Variant YAML 規格

## 目的
以 YAML 描述站點行為與回退策略，讓 Selector/Extractor 可配置、可版本化。

## Profile 結構（site-profiles/*.yaml）
```yaml
version: 1
site: medium.com
match: ["medium.com"]
selectors:
  target_elements:
    - article
    - .post-content
    - .entry-content
  excluded_selector: |
    [data-testid=\"recommendation\"], .related-posts, .sidebar, .footer
  excluded_tags: [script, style, nav, header, footer, aside, form]
  fallback_chain:
    - specific_article
    - content_classes
    - content_ids
    - content_areas
    - main_element
    - generic_content
render:
  wait_for: 'js:() => document.querySelector("article") !== null'
  scroll: 0.3    # 0~1 視窗高度比例
  timeout_ms: 5000
  js_enabled: false
```

## Variant 結構（variants/*.yaml）
```yaml
name: v1
thresholds:
  quality_min: 0.6
  quality_strict: 0.7
weights: {len: 0.3, paragraphs: 0.3, link_density: 0.2, structure: 0.2}
overrides:
  medium.com:
    thresholds: {quality_min: 0.65}
```

## 規則
- match 支援多域名；最先匹配者生效。
- fallback_chain 對應程式中的優先級組；缺省時使用預設順序。
- render.wait_for/scroll/timeout_js 僅在需要 JS 渲染時讀取；預設不啟用 JS。
- profile/variant 皆需 version/name，並在輸出 sidecar 中落盤。

## 檔案位置
- `phase11-profiles/site-profiles/*.yaml`
- `phase11-profiles/variants/*.yaml`

