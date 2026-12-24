// Optional development recorder. No player controls or gameplay objects are supplied.
#include "CoreMinimal.h"
#include "ObserverDepth.h"
#include "AudioDevice.h"
#include "AudioMixerDevice.h"
#include "AudioMixerPlatformNonRealtime.h"
#include "Misc/CoreDelegates.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"
#include "Slate/SceneViewport.h"
#include "UnrealClient.h"

namespace
{
struct FKeyChange
{
    FKey Key;
    bool Press;
};

class FAuteurObserverModule final : public IModuleInterface
{
    FString Folder;
    FString Trace;
    TMap<int32, TArray<FKeyChange>> Changes;
    TUniquePtr<FArchive> Video;
    int32 Tick = 0;
    int32 End = 0;
    int32 FirstCapture = 0;
    int32 LastCapture = 0;
    int32 Stride = 1;
    int32 Pending = -1;
    int32 FrameCount = 0;
    bool bFailed = false;
    bool bRunning = false;

    FObserverDepth Depth;
    bool bWithDepth = false;
    bool bWithSound = false;
    bool bRecording = false;
    int32 SoundTick = 0;
    Audio::FMixerPlatformNonRealtime* Renderer = nullptr;

    void RenderMix()
    {
        if (bRunning && bRecording && Renderer && SoundTick < Tick)
        {
            Renderer->RenderAudio(double(Tick-SoundTick) / 60.);
            SoundTick = Tick;
        }
    }


    bool StartMix(UWorld* World)
    {
        if (!bWithSound) return true;
        FAudioDevice* Audio = World->GetAudioDeviceRaw();
        if (!Audio || !Audio->IsNonRealtime()) return false;
        auto* Platform = static_cast<Audio::FMixerDevice*>(Audio)->GetAudioMixerPlatform();
        if (!Platform || !Platform->IsNonRealtime()) return false;
        Renderer = static_cast<Audio::FMixerPlatformNonRealtime*>(Platform);
        Renderer->SetRenderOnRequestOnly(true);
        Audio->StartRecording(nullptr, float(End)/60.f + .10f);
        bRecording = true;
        return true;
    }

    bool EndMix(UWorld* World)
    {
        if (!bWithSound) return true;
        FAudioDevice* Audio = World->GetAudioDeviceRaw();
        if (!bRecording || !Audio || !Audio->IsNonRealtime()) return false;
        RenderMix();
        Renderer->SetRenderOnRequestOnly(false);
        Renderer = nullptr;
        bRecording = false;
        float Channels = 0.f;
        float SampleRate = 0.f;
        const auto& Data = Audio->StopRecording(nullptr, Channels, SampleRate);
        if (Data.Num() <= 0 || Channels < 1.f || SampleRate < 8000.f) return false;
        const FString Summary = FString::Printf(TEXT("%.0f %.0f %d\n"), SampleRate, Channels, Data.Num());
        TUniquePtr<FArchive> Stream(IFileManager::Get().CreateFileWriter(*(Folder / TEXT("mix.f32"))));
        if (!Stream) return false;
        Stream->Serialize(const_cast<float*>(Data.GetData()), int64(Data.Num())*sizeof(float));
        if (!Stream->Close() || Stream->IsError()) return false;
        return FFileHelper::SaveStringToFile(Summary, *(Folder / TEXT("mix.info")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }

    bool ReadTape()
    {
        TArray<FString> Rows;
        if (!FFileHelper::LoadFileToStringArray(Rows, *(Folder / TEXT("tape.txt"))) || Rows.IsEmpty()) return false;
        TArray<FString> Header;
        if (Rows[0].ParseIntoArrayWS(Header) != 4) return false;
        End = FCString::Atoi(*Header[0]);
        FirstCapture = FCString::Atoi(*Header[1]);
        LastCapture = FCString::Atoi(*Header[2]);
        Stride = FCString::Atoi(*Header[3]);
        if (End < 1 || End > 18000 || FirstCapture < 0 || LastCapture > End ||
            FirstCapture > LastCapture || Stride < 1 || (LastCapture-FirstCapture+Stride-1)/Stride > 3600) return false;
        for (int32 I=1; I<Rows.Num(); ++I)
        {
            if (Rows[I].IsEmpty()) continue;
            TArray<FString> Words;
            if (Rows[I].ParseIntoArrayWS(Words) != 3) return false;
            const int32 When = FCString::Atoi(*Words[0]);
            const FKey Key{FName(*Words[1])};
            if (When < 0 || When >= End || !Key.IsValid() || (Words[2] != TEXT("+") && Words[2] != TEXT("-"))) return false;
            Changes.FindOrAdd(When).Add(FKeyChange{Key, Words[2] == TEXT("+")});
        }
        if (LastCapture > FirstCapture)
        {
            Video.Reset(IFileManager::Get().CreateFileWriter(*(Folder / TEXT("pixels.bgra"))));
            if (!Video) return false;
        }
        return true;
    }

    void Finish(bool bBad)
    {
        bRunning = false;
        bFailed |= bBad || Pending != -1;
        if (bWithDepth && !Depth.Close()) bFailed = true;
        if (Video)
        {
            if (!Video->Close()) bFailed = true;
            Video.Reset();
        }
        Trace += FString::Printf(TEXT("end\t%d\t%d\t%d\n"), Tick, FrameCount, int32(bFailed));
        const bool bSaved = FFileHelper::SaveStringToFile(Trace, *(Folder / TEXT("trace.tsv")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if (!bSaved || bFailed)
        {
            UE_LOG(LogTemp, Error, TEXT("Test take failed at %d with %d frames"), Tick, FrameCount);
        }
        FPlatformMisc::RequestExit(false);
    }

    static bool IsPlay(UWorld* World)
    {
        return World && World->WorldType == EWorldType::Game && World->HasBegunPlay();
    }

    void Before(UWorld* World, ELevelTick LevelTick, float Delta)
    {
        if (!bRunning || !IsPlay(World)) return;
        if (!Tick && !StartMix(World)) { Finish(true); return; }
        if (Tick >= End || Pending != -1)
        {
            Finish(!EndMix(World) || Pending != -1);
            return;
        }
        if (const auto* Input = Changes.Find(Tick))
        {
            UGameViewportClient* View = World->GetGameViewport();
            APlayerController* PC = World->GetFirstPlayerController();
            if (!PC) { Finish(true); return; }
            const auto Device = IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
            for (const FKeyChange& Change : *Input)
            {
                const FInputKeyEventArgs Args(View ? View->GetGameViewport() : nullptr, Device, Change.Key,
                    Change.Press ? IE_Pressed : IE_Released, Change.Press ? 1.f : 0.f, false, FPlatformTime::Cycles64());
                // Both paths go through Unreal's normal player input stack.
                const bool bHandled = View ? View->InputKey(Args) : PC->InputKey(Args);
                Trace += FString::Printf(TEXT("key\t%d\t%s\t%d\t%d\n"), Tick, *Change.Key.ToString(), int32(Change.Press), int32(bHandled));
            }
        }
    }

    void Pose(APlayerController* PC, const FString& Label, const FVector& Position, const FRotator& Angles)
    {
        FVector2D Screen(-1, -1);
        const bool bProjected = PC && PC->ProjectWorldLocationToScreen(Position, Screen, true);
        Trace += FString::Printf(TEXT("pose\t%d\t%s\t%.5f\t%.5f\t%.5f\t%.5f\t%.5f\t%.5f\t%d\t%.3f\t%.3f\n"),
            Tick, *Label, Position.X, Position.Y, Position.Z, Angles.Pitch, Angles.Yaw, Angles.Roll,
            int32(bProjected), Screen.X, Screen.Y);
    }

    void Labels(APlayerController* PC, const TArray<FName>& Tags, const FVector& Position, const FRotator& Angles)
    {
        for (const FName& Tag : Tags)
        {
            const FString Text = Tag.ToString();
            if (Text.StartsWith(TEXT("Mark."))) Pose(PC, Text.Mid(5), Position, Angles);
            if (Text.StartsWith(TEXT("Read.")))
            {
                FString Name, Value;
                if (Text.Mid(5).Split(TEXT("="), &Name, &Value))
                {
                    Trace += FString::Printf(TEXT("read\t%d\t%s\t%s\n"), Tick, *Name, *Value);
                }
            }
        }
    }

    void After(UWorld* World, ELevelTick LevelTick, float Delta)
    {
        if (!bRunning || !IsPlay(World)) return;
        if (Tick == 0)
        {
            UE_LOG(LogTemp, Display, TEXT("AuteurMap %s"), *World->GetMapName());
            for (const TCHAR* Name : {TEXT("sg.ViewDistanceQuality"), TEXT("sg.AntiAliasingQuality"),
                 TEXT("sg.ShadowQuality"), TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ReflectionQuality"),
                 TEXT("sg.PostProcessQuality"), TEXT("sg.TextureQuality"), TEXT("sg.EffectsQuality"),
                 TEXT("sg.FoliageQuality"), TEXT("sg.ShadingQuality"), TEXT("r.ScreenPercentage")})
            {
                if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
                    UE_LOG(LogTemp, Display, TEXT("AuteurSetting %s=%s"), Name, *Var->GetString());
            }
        }
        Trace += FString::Printf(TEXT("step\t%d\t%.9f\n"), Tick, Delta);
        APlayerController* PC = World->GetFirstPlayerController();
        if (PC)
        {
            FVector Eye;
            FRotator Rotation;
            PC->GetPlayerViewPoint(Eye, Rotation);
            Pose(nullptr, TEXT("eye"), Eye, Rotation);
            if (PC->PlayerCameraManager)
            {
                Trace += FString::Printf(TEXT("read\t%d\tfov\t%.4f\n"), Tick, PC->PlayerCameraManager->GetFOVAngle());
            }
            if (APawn* Pawn = PC->GetPawn()) Pose(PC, TEXT("pawn"), Pawn->GetActorLocation(), Pawn->GetActorRotation());
        }
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            AActor* Actor = *It;
            if (Actor->Tags.IsEmpty()) continue;
            Labels(PC, Actor->Tags, Actor->GetActorLocation(), Actor->GetActorRotation());
            if (!Actor->ActorHasTag(TEXT("ObserveParts"))) continue;
            TInlineComponentArray<USceneComponent*> Parts(Actor);
            for (const USceneComponent* Part : Parts)
            {
                if (Part && !Part->ComponentTags.IsEmpty()) Labels(PC, Part->ComponentTags, Part->GetComponentLocation(), Part->GetComponentRotation());
            }
        }
        if (Tick >= FirstCapture && Tick < LastCapture && (Tick-FirstCapture)%Stride == 0)
        {
            if (bWithDepth && !Depth.At(PC, Tick))
            {
                UE_LOG(LogTemp, Error, TEXT("Depth capture failed at sample %d"), Tick);
                Finish(true);
                return;
            }
            Pending = Tick;
            FScreenshotRequest::RequestScreenshot(false);
        }
        ++Tick;
    }

    void Pixels(int32 Width, int32 Height, const TArray<FColor>& Data)
    {
        if (!bRunning || Pending < 0 || !Video) return;
        if (Width <= 0 || Height <= 0 || int64(Width)*Height != Data.Num() || Data.Num() > 3840 * 2160)
        {
            Finish(true);
            return;
        }
        Video->Serialize(const_cast<FColor*>(Data.GetData()), int64(Data.Num())*sizeof(FColor));
        Trace += FString::Printf(TEXT("image\t%d\t%d\t%d\t%d\n"), Pending, FrameCount, Width, Height);
        ++FrameCount;
        Pending = -1;
        if (Video->IsError()) Finish(true);
    }

public:
    void StartupModule() override
    {
        if (!FParse::Value(FCommandLine::Get(), TEXT("AuteurReviewDir="), Folder) || Folder.IsEmpty()) return;
        bWithSound = FParse::Param(FCommandLine::Get(), TEXT("AuteurReviewAudio"));
        bWithDepth = FParse::Param(FCommandLine::Get(), TEXT("AuteurReviewDepth"));
        if (!ReadTape() || (bWithDepth && (!Video || !Depth.Open(Folder))))
        {
            UE_LOG(LogTemp, Error, TEXT("Observer could not read test tape"));
            FPlatformMisc::RequestExit(false);
            return;
        }
        if (bWithSound) FCoreDelegates::OnEndFrame.AddRaw(this, &FAuteurObserverModule::RenderMix);
        FApp::SetUseFixedTimeStep(true);
        FApp::SetFixedDeltaTime(1./60.);
        bRunning = true;
        FWorldDelegates::OnWorldPreActorTick.AddRaw(this, &FAuteurObserverModule::Before);
        FWorldDelegates::OnWorldTickEnd.AddRaw(this, &FAuteurObserverModule::After);
        UGameViewportClient::OnScreenshotCaptured().AddRaw(this, &FAuteurObserverModule::Pixels);
    }

    void ShutdownModule() override
    {
        FCoreDelegates::OnEndFrame.RemoveAll(this);
        FWorldDelegates::OnWorldPreActorTick.RemoveAll(this);
        FWorldDelegates::OnWorldTickEnd.RemoveAll(this);
        UGameViewportClient::OnScreenshotCaptured().RemoveAll(this);
    }
};
}

IMPLEMENT_MODULE(FAuteurObserverModule, AuteurObserver)
