# Sample Input Excel Fixture

To create `input.xlsx` fixture, use the following data:

| ozon_sku | name | category |
|----------|------|----------|
| TEST001 | Wireless Mouse | мыши компьютерные |
| TEST002 | USB-C Hub | хабы usb |
| TEST003 | Wireless Keyboard | клавиатуры беспроводные |

You can create this file in Python:

```python
import pandas as pd

data = {
    "ozon_sku": ["TEST001", "TEST002", "TEST003"],
    "name": ["Wireless Mouse", "USB-C Hub", "Wireless Keyboard"],
    "category": ["мыши компьютерные", "хабы usb", "клавиатуры беспроводные"]
}

df = pd.DataFrame(data)
df.to_excel("tests/fixtures/input.xlsx", index=False)
```
