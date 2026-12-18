# Contributing to Sakura AI · 參與 Sakura AI

Help us test a workflow, fix an unclear instruction or submit a small patch. Reports in English and Traditional Chinese are welcome.

歡迎用繁體中文或英文回報。第一次使用卡住的步驟、成功配對的環境，以及能穩定重現的錯誤，都能幫助下一位使用者。

## Give feedback · 提供回饋

- Start with the [offline demo and field tests](docs/field-test.md). One platform is enough. Skip anything you cannot test.
- Open **Issues → New issue**. Choose **User feedback** to describe an experience or suggest a change. Choose **Bug report** for a reproducible failure.
- Please keep all reports public-safe. For privacy leaks or security concerns, follow [SECURITY.md](SECURITY.md).

先試[離線示範或單一平台測試](docs/field-test.md)。在 Issues 選擇使用回饋或錯誤回報，寫明版本、步驟及結果。請用虛構內容，並註明哪些步驟尚未測試。資安或隱私問題請先看[安全指南](SECURITY.md)。

## Run the local checks · 本機檢查

Use Python 3.11 or newer from the repository root. Create and activate a virtual environment using the [English](README.md) or [繁體中文](README.zh-TW.md) guide. On Windows you can run the commands below with `.venv\Scripts\python.exe` in place of `python`.

請在專案根目錄使用虛擬環境。以下檢查不需要真實帳號或 API 金鑰。

```sh
python -m pip install -e . ruff
python -m ruff check sakura tests
python -m ruff format --check sakura tests
python -m unittest discover -s tests -v
python -m sakura --demo
```

## Submit a patch · 提交修改

1. Create a branch from the latest `main`. Keep one user-visible change per pull request.
2. For a bug, add a test that fails before the fix. Use synthetic events and local test servers. Check that private notes stay out of groups.
3. Update both guides when settings or commands change. Keep paid options off by default.
4. Inspect the staged diff. Describe what you tested, which features were simulated and what remains unverified.

每次提交聚焦一項改動。修正錯誤時附上能重現問題的測試。變更指令或設定時，同步更新中英文指南。送出前檢查差異，確認沒有個資或憑證。

Contributions are shared under the [MIT license](LICENSE). 提交的內容採用 [MIT 授權](LICENSE)。
