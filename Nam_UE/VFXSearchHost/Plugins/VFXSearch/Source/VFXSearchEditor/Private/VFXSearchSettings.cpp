#include "VFXSearchSettings.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"

UVFXSearchSettings::UVFXSearchSettings()
{
}

static FString ResolveRepoRelativePath(const FString& ConfiguredPath, const FString& DefaultSubfolder)
{
	FString Candidate = ConfiguredPath;
	if (Candidate.IsEmpty())
	{
		// ProjectDir is .../VFXSearchHost/, repo root is one directory above.
		Candidate = FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), DefaultSubfolder);
	}
	else if (FPaths::IsRelative(Candidate))
	{
		Candidate = FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), Candidate);
	}
	FPaths::CollapseRelativeDirectories(Candidate);
	return FPaths::ConvertRelativePathToFull(Candidate);
}

FString UVFXSearchSettings::ResolveSearchBEPath() const
{
	return ResolveRepoRelativePath(SearchBEPath, TEXT("SearchBE"));
}

FString UVFXSearchSettings::ResolveVFXDataPath() const
{
	return ResolveRepoRelativePath(VFXDataPath, TEXT("VFXData"));
}

FString UVFXSearchSettings::ResolvePythonExecutable() const
{
	if (!PythonExecutable.IsEmpty() && PythonExecutable != TEXT("python"))
	{
		if (FPaths::IsRelative(PythonExecutable))
		{
			FString Full = FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), PythonExecutable);
			FPaths::CollapseRelativeDirectories(Full);
			if (FPaths::FileExists(Full))
			{
				return Full;
			}
		}
		return PythonExecutable;
	}

	// Auto-detect local venv in repo root if present
	const FString LocalVenv = FPaths::ConvertRelativePathToFull(
		FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT(".venv"), TEXT("Scripts"), TEXT("python.exe")));
	if (FPaths::FileExists(LocalVenv))
	{
		return LocalVenv;
	}
	return TEXT("python");
}

FString UVFXSearchSettings::GetServerBaseUrl() const
{
	return FString::Printf(TEXT("http://127.0.0.1:%d"), ServerPort);
}
