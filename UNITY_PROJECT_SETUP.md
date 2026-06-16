# Unity Project Setup After Git Pull

The Unity project is not the repository root. Open this folder in Unity Hub:

```text
VFXsearch/Unity CLI
```

Do not add/open only `VFXsearch` in Unity Hub. The repo root contains Python backend, notes, papers, and the Unity project as a subfolder, so Unity Hub will not recognize the repo root as a Unity project.

## Required Unity Version

This project was saved with:

```text
Unity 2022.3.62f3
```

Unity Hub should install or select `2022.3.62f3` when opening `Unity CLI`.

## First-Time Pull Steps

From the repository root:

```powershell
git lfs install
git lfs pull
powershell -ExecutionPolicy Bypass -File .\check_unity_project_pull.ps1
```

Then in Unity Hub:

1. Click `Add`.
2. Select the folder `VFXsearch/Unity CLI`.
3. Open with Unity `2022.3.62f3`.
4. Let Unity rebuild `Library/` and import packages. This can take a while.

## Why Git LFS Matters

Many Unity assets are stored through Git LFS, including images, prefabs, PDFs, and some binary assets. If LFS files are not pulled, Unity may see small text pointer files instead of real assets, which can cause missing prefabs, broken materials, import errors, or package initialization problems.

If Unity reports missing components or broken assets after cloning, run:

```powershell
git lfs pull
```

Then reopen the project.

## Required Project Files

Unity Hub recognizes `Unity CLI` as a project because these files/folders exist:

```text
Unity CLI/Assets/
Unity CLI/Packages/manifest.json
Unity CLI/Packages/packages-lock.json
Unity CLI/ProjectSettings/ProjectVersion.txt
```

Generated folders such as `Library/`, `Temp/`, `Logs/`, `UserSettings/`, and `VFXData/` are intentionally ignored and should be recreated locally.

