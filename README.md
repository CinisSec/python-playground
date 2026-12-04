## Dependencies

### jisho-tui-detail.py

| Package | Purpose |
|---------|---------|
| `httpx` | HTTP client for Jisho API requests |
| `textual` | TUI framework |

### jp_book_analytics.py

| Package | Purpose |
|---------|---------|
| `flask` | Web server / templating |

> Standard library only: `csv`, `re`, `collections`, `pathlib`

### jp_book_manager.py

| Package | Purpose |
|---------|---------|
| `textual` | TUI framework |
| `prompt_toolkit` | Better Kanji support while editing cells |
> Standard library only: `csv`, `pathlib`

### not-jira.py

| Package | Purpose |
|---------|---------|
| textual | TUI framework |
| sqlite3 | Sqlite database |

## Sample CSV

```
Title;Status;Completion;Author;Series;Enjoyment;Furigana;Type;Difficulty;Location
1話10分 恐怖文庫;;一章･雨の日の妹;様々な著者;1話10分;上;半;本;土;🇳🇱
1話10分 裏切文庫;;;様々な著者;1話10分;;半;本;;🇳🇱
5秒後に意外な結末 パンドラの赤い箱;;;様々な著者;5秒後に意外な結末;;半;本;;🇳🇱
5秒後に意外な結末 ミノタウロスの青い迷宮 ;;;様々な著者;5秒後に意外な結末;;半;本;土;🇳🇱
5分後に意外な結末 3 白い恐怖;;;様々な著者;5秒後に意外な結末;;半;本;;🇳🇱
5分後に意外な結末 全5巻セット;;;様々な著者;5秒後に意外な結末;;半;本;;🇳🇱
5分後に意外な結末ex 亜麻色の糸で紡がれた物語;;;様々な著者;5秒後に意外な結末;;半;本;;🇳🇱
7SEEDS(セブンシーズ)(1);🌕;読了(2026年7月);田村由美;7SEEDS;;全;少女漫画;;🇳🇱
```
