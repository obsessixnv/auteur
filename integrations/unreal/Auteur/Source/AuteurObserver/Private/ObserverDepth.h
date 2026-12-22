// An opt-in depth witness. This view never drives movement or takes over
// the game camera. Render only the requested picture samples.
#pragma once

#include "CoreMinimal.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "UObject/StrongObjectPtr.h"

class APlayerController;

class FObserverDepth
{
public:
    bool Open(const FString& Folder);
    bool At(APlayerController* PC, int32 Tick);
    bool Close();

private:
    // The launcher currently offers only 16:9 sizes. Reject split or letterboxed
    // projections instead of silently assigning a depth to the wrong pixel.
    static constexpr int32 W = 320;
    static constexpr int32 H = 180;
    TStrongObjectPtr<USceneCaptureComponent2D> Sensor;
    TStrongObjectPtr<UTextureRenderTarget2D> Target;
    TUniquePtr<FArchive> Depth;
    TArray<FLinearColor> Color;
    TArray<float> Axial;
    bool Init(APlayerController* PC);
};
