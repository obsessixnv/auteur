#include "ObserverDepth.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "SceneView.h"
#include "Slate/SceneViewport.h"
#include "UnrealClient.h"

bool FObserverDepth::Open(const FString& Folder)
{
    Depth.Reset(IFileManager::Get().CreateFileWriter(*(Folder / TEXT("depth.f32"))));
    if (!Depth) return false;
    const int32 Header[] = { W, H };
    Depth->Serialize(const_cast<int32*>(Header), sizeof(Header));
    return !Depth->IsError();
}

bool FObserverDepth::Init(APlayerController* PC)
{
    UWorld* World = PC->GetWorld();
    if (!World) return false;
    Target.Reset(NewObject<UTextureRenderTarget2D>(GetTransientPackage(), NAME_None, RF_Transient));
    Target->ClearColor = FLinearColor::Black;
    Target->bAutoGenerateMips = false;
    Target->InitCustomFormat(W, H, PF_A32B32G32R32F, true);
    Target->UpdateResourceImmediate(true);
    Sensor.Reset(NewObject<USceneCaptureComponent2D>(World, NAME_None, RF_Transient));
    Sensor->bCaptureEveryFrame = false;
    Sensor->bCaptureOnMovement = false;
    Sensor->bAlwaysPersistRenderingState = false;
    Sensor->bRenderInMainRenderer = false;
    Sensor->TextureTarget = Target.Get();
    Sensor->CaptureSource = SCS_SceneDepth;
    Sensor->bUseCustomProjectionMatrix = true;
    Sensor->RegisterComponentWithWorld(World);
    Axial.SetNumUninitialized(W * H);
    return Sensor->IsRegistered();
}

bool FObserverDepth::At(APlayerController* PC, int32 Tick)
{
    if (!Depth || !PC || !PC->PlayerCameraManager || !PC->GetLocalPlayer()) return false;
    UGameViewportClient* Client = PC->GetWorld()->GetGameViewport();
    FViewport* Viewport = Client ? Client->GetGameViewport() : nullptr;
    FSceneViewProjectionData Data;
    if (!Viewport || !PC->GetLocalPlayer()->GetProjectionData(Viewport, Data)) return false;
    const FIntRect Expected(FIntPoint::ZeroValue, Viewport->GetSizeXY());
    if (!Data.IsPerspectiveProjection() || Expected != Data.GetConstrainedViewRect() ||
        Expected.Height() * W != Expected.Width() * H)
    {
        UE_LOG(LogTemp, Error, TEXT("Depth recording requires a single full-size 16:9 perspective view"));
        return false;
    }
    if (!Sensor && !Init(PC)) return false;
    if (Sensor->GetWorld() != PC->GetWorld()) return false;
    FVector Eye;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Eye, Rotation);
    Sensor->CustomProjectionMatrix = Data.ProjectionMatrix;
    Sensor->FOVAngle = PC->PlayerCameraManager->GetFOVAngle();
    Sensor->SetWorldLocationAndRotation(Eye, Rotation);
    Sensor->CaptureScene();
    FTextureRenderTargetResource* Pixels = Target->GameThread_GetRenderTargetResource();
    if (!Pixels || !Pixels->ReadLinearColorPixels(Color, FReadSurfaceDataFlags(RCM_MinMax)) ||
        Color.Num() != W * H) return false;
    for (int32 I=0; I<Axial.Num(); ++I)
    {
        Axial[I] = Color[I].R;
    }
    Depth->Serialize(&Tick, sizeof(Tick));
    Depth->Serialize(Axial.GetData(), Axial.Num()*sizeof(float));
    return !Depth->IsError();
}

bool FObserverDepth::Close()
{
    if (Sensor)
    {
        if (Sensor->IsRegistered()) Sensor->UnregisterComponent();
        Sensor->TextureTarget = nullptr;
        Sensor.Reset();
    }
    Target.Reset();
    if (!Depth) return true;
    const bool bGood = Depth->Close() && !Depth->IsError();
    Depth.Reset();
    return bGood;
}
