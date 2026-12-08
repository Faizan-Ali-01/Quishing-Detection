"""Apply the checkpoint-control fixes to the existing QR training notebook.
Run from repo root: python backend/scripts/fix_qr_notebook.py
Creates a .bak copy; refuses unexpected notebook versions.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

DEFAULT = Path("Notebooks/qr/QR_Model_MobileNetV3.ipynb")


def patch_notebook(path):
    original = path.read_text(encoding="utf-8")
    notebook = json.loads(original)
    candidates = [c for c in notebook["cells"] if c.get("cell_type") == "code" and "def run_stage(" in "".join(c["source"])]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one training-controller cell")
    cell = candidates[0]
    source = "".join(cell["source"])
    if "GLOBAL_BEST_CHECKPOINT_FIX" in source:
        return False
    replacements = [
        ('    for epoch in range(start_epoch, max_epochs + 1):',
         '    # GLOBAL_BEST_CHECKPOINT_FIX: compare across both stages, but keep stage-local patience.\n    global_best_loss = min(history["stage1"]["val_loss"] + history["stage2"]["val_loss"], default=float("inf"))\n    # A resumed final epoch may leave the loop empty; keep epoch defined.\n    epoch = start_epoch - 1\n    for epoch in range(start_epoch, max_epochs + 1):'),
        ('            # Best model weights are saved separately from the resumable state.\n            atomic_save_to_drive(model.state_dict(), BEST_MODEL_PATH)\n            print("New best validation loss — best_model.pth updated.")\n        else:\n            patience_counter += 1',
         '        else:\n            patience_counter += 1\n\n        # Never replace a better earlier-stage checkpoint with weaker weights.\n        if val_loss < global_best_loss:\n            global_best_loss = val_loss\n            atomic_save_to_drive(model.state_dict(), BEST_MODEL_PATH)\n            print("New global best validation loss — best_model.pth updated.")'),
    ]
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError(f"Unexpected training cell; missing unique anchor: {old!r}")
        source = source.replace(old, new, 1)
    compile(source, str(path), "exec")
    cell["source"] = source.splitlines(keepends=True)
    backup = path.with_suffix(path.suffix + ".bak")
    if backup.exists():
        raise FileExistsError(f"Backup already exists: {backup}")
    backup.write_text(original, encoding="utf-8")
    path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path, nargs="?", default=DEFAULT)
    args = parser.parse_args()
    print("Patched; original backed up." if patch_notebook(args.notebook) else "Already patched.")
