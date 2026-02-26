"""
Мигрирует данные из старой структуры с датами в новую.

Выполняет:
1. Переносит все SKU из data/out/YYYY-MM-DD/*/ в data/out/completed/
2. Переносит категории из _type_*/ в data/out/types/
3. Создаёт metadata.json с датой создания

Usage:
    python scripts/migrate_old_data.py
"""

import json
import shutil
from datetime import datetime
from pathlib import Path


def migrate():
    """Migrate data from old date-based structure to new flat structure."""
    old_base = Path("data/out")
    new_completed = Path("data/out/completed")
    new_types = Path("data/out/types")

    # Создаём новые папки
    new_completed.mkdir(parents=True, exist_ok=True)
    new_types.mkdir(parents=True, exist_ok=True)

    # Находим все папки с датами (формат YYYY-MM-DD)
    date_dirs = [d for d in old_base.glob("*-*-*") if d.is_dir() and not d.name.startswith("_")]

    if not date_dirs:
        print("No date folders found in data/out/")
        return

    print(f"Found {len(date_dirs)} date folders to migrate")

    sku_migrated = 0
    sku_skipped = 0
    types_migrated = 0

    for date_dir in date_dirs:
        print(f"\nProcessing {date_dir.name}...")

        # Миграция SKU (все папки кроме начинающихся с _type_)
        for sku_dir in date_dir.glob("*/"):
            if sku_dir.name.startswith("_type_"):
                continue  # Категории обрабатываем отдельно

            new_path = new_completed / sku_dir.name

            if new_path.exists():
                print(f"  Skipping SKU {sku_dir.name} - already exists in completed/")
                sku_skipped += 1
                continue

            # Копируем папку SKU
            shutil.copytree(sku_dir, new_path)
            sku_migrated += 1

            # Создаём metadata.json
            metadata = {
                "created_at": date_dir.name,  # Исходная дата
                "migrated_at": datetime.now().isoformat(),
                "original_path": str(sku_dir.relative_to(old_base))
            }
            with open(new_path / "metadata.json", "w", encoding="utf-8") as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)

            print(f"  Migrated SKU {sku_dir.name}")

        # Миграция категорий (_type_*)
        for type_dir in date_dir.glob("_type_*"):
            type_name = type_dir.name.replace("_type_", "")
            new_path = new_types / type_name

            if not new_path.exists():
                shutil.copytree(type_dir, new_path)
                types_migrated += 1

                # Создаём last_updated.txt
                with open(new_path / "last_updated.txt", "w", encoding="utf-8") as f:
                    f.write(f"{date_dir.name}\n")

                print(f"  Migrated type '{type_name}'")
            else:
                print(f"  Type '{type_name}' already exists, skipping")

    # Итоговая статистика
    print("\n" + "=" * 50)
    print("Migration complete!")
    print(f"  SKUs migrated: {sku_migrated}")
    print(f"  SKUs skipped: {sku_skipped}")
    print(f"  Types migrated: {types_migrated}")
    print(f"\nNew structure:")
    print(f"  data/out/completed/ - {len(list(new_completed.glob('*')))} SKUs")
    print(f"  data/out/types/ - {len(list(new_types.glob('*')))} types")
    print("\nNote: Old date folders are still intact.")
    print("You can manually delete them after verifying the migration.")


if __name__ == "__main__":
    migrate()
