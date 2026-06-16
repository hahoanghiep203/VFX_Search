# Open This Folder In Unity Hub

This folder, `Unity CLI`, is the Unity project root.

Open this exact folder in Unity Hub:

```text
VFXsearch/Unity CLI
```

Do not open the parent repo folder `VFXsearch`, because that folder also contains the Python backend, notes, papers, and survey app.

Expected Unity version:

```text
2022.3.62f3
```

If assets or components are missing after cloning, go to the repository root and run:

```powershell
git lfs install
git lfs pull
powershell -ExecutionPolicy Bypass -File .\check_unity_project_pull.ps1
```

Unity will recreate ignored generated folders such as `Library/`, `Temp/`, `Logs/`, and `UserSettings/`.

