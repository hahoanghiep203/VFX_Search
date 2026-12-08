# Unity Project Setup

Open [Unity CLI](../Unity%20CLI/) in Unity Hub with Editor `2022.3.62f3`.

From the VFX Search root, initialize Git LFS and run the checkout check.
For a remote clone, run `git lfs pull` before checking the files.

```powershell
git lfs install
powershell -ExecutionPolicy Bypass -File ".\Unity CLI\scripts\check_unity_project_pull.ps1"
```

On Ubuntu, run `bash "Unity CLI/scripts/setup_ubuntu.sh"` to install Unity
Hub and initialize Git LFS. In Unity Hub, sign in, install Editor
`2022.3.62f3`, and add `Unity CLI` as a project.

Keep `Assets/` and its `.meta` files together to preserve scene references.
Unity recreates its local caches during import.
