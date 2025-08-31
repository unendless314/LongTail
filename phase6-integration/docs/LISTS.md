# Controlled Lists

本文件描述以「外部清單」維護而非 schema 硬編碼的受控詞彙。此作法保留契約嚴格性（鍵與型別）同時允許業務側動態調整值集合。

通用規則
- 清單為建議性（Should）；寫入端應盡量遵循；讀取端不得假設固定枚舉。
- CI 可選擇加入「值是否落在清單內」的提示性告警（非阻斷）。

## Urgency Levels（Step 1/2）

- 檔案位置（範例）：`docs/lists/urgency_levels.example.txt`
- 格式：每行一個值，小寫；`#` 開頭為註解。
- Schema：`urgency` 使用自由字串（string），不以 enum 限定。

建議初始值（見範例檔）：
- breaking
- launch
- funding
- update
- normal

維護方式
- 需要新增或調整時，直接修改清單檔再提 PR；相關變動可在 release note 中公佈。

## Categories（Step 3）

- 檔案位置（範例）：`docs/lists/categories.example.txt`
- 格式：每行一個值，小寫；`#` 開頭為註解。
- Schema：`category` 使用自由字串（string）, 不以 enum 限定。

建議初始值（見範例檔）：
- defi, nft, gaming, infrastructure, layer1, layer2, other

## Stages（Step 3）

- 檔案位置（範例）：`docs/lists/stages.example.txt`
- 格式：每行一個值，小寫；`#` 開頭為註解。
- Schema：`stage` 使用自由字串（string）, 不以 enum 限定。

建議初始值（見範例檔）：
- concept, development, testnet, mainnet, live, unknown
