# 5. Implementation and Reproducibility Notes

## 5.1 Repository components used by this draft

- Note/ contains workflow and research design notes.
- Search BE/ contains converter, translator, search engine, and debug tests.
- Papers/LaTex Files/ contains JST template and current manuscript drafts.
- Unity CLI/ contains Stage 1 data roots for representations and captured frames.

## 5.2 Core scripts

1. convert_be.py
   - Converts Stage 1 representation JSON to Stage 2 search JSON.
   - Produces semantic description from frames via selected provider.
   - Emits deterministic 1536-d embedding from description text.

2. engine.py
   - Loads folder, combined-object, or list-based database forms.
   - Normalizes Stage 1 and Stage 2 schemas to a common internal format.
   - Computes semantic and kinematic distance ranking.

3. translator.py
   - Translates free-form user text to kinematic query JSON.
   - Supports local Ollama and Google AI Studio endpoints.

4. debug_suite.py
   - Creates mock database and runs semantic-only, kinematic-only, and optional provider tests.

## 5.3 Reproducible command examples

From workspace root:

```powershell
Set-Location "d:/F1/VFXsearch/Search BE"
d:/F1/VFXsearch/.venv/Scripts/python.exe debug_suite.py
```

Minimal conversion test with local provider:

```powershell
Set-Location "d:/F1/VFXsearch/Search BE"
d:/F1/VFXsearch/.venv/Scripts/python.exe convert_be.py --provider ollama --model gemma4:e4b --max-effects 1 --max-frames 2 --timeout-seconds 30 --max-retries 1 --output database.converted.ollama.test.json
```

Custom search runner:

```powershell
Set-Location "d:/F1/VFXsearch/Search BE"
d:/F1/VFXsearch/.venv/Scripts/python.exe my_search.py
```

## 5.4 Provider and runtime settings

- Provider choices: google_ai_studio, ollama.
- Important environment variables: GOOGLE_API_KEY, LLM_PROVIDER, LLM_MODEL, DATABASE_PATH.
- Timeout and retry controls are explicit CLI arguments in converter and translator paths.

## 5.5 Data compatibility behavior

The backend is designed to tolerate multiple data entry points:
- folder of per-effect JSON records,
- combined object with effects array,
- plain list of effects.

This reduces friction during staged development where Stage 1 and Stage 2 schemas evolve in parallel.

## 5.6 Reproducibility caveats

1. Semantic quality depends on provider output quality and frame selection.
2. Current semantic query path in search is limited unless explicit query embedding is supplied.
3. Converted embeddings are deterministic hashed vectors, useful for stable tests but not equivalent to production semantic embedding APIs.
