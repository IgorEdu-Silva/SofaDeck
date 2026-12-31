KNOWN = {
    ("Dolphin.ini", "Core"): (
        "SkipIPL=True JITFollowBranch=True Fastmem=True PageTableFastmem=True FastmemArena=True LargeEntryPointsMap=True "
        "AccurateCPUCache=False DSPHLE=True MaxFallback=100 TimingVariance=40 CorrectTimeDrift=False "
        "RushFramePresentation=False SmoothEarlyPresentation=False CPUThread=True LoadGameIntoMemory=False SyncOnSkipIdle=True "
        "DefaultISO= EnableCheats=False SelectedLanguage=0 OverrideRegionSettings=False DPL2Decoder=False AudioLatency=20 "
        "AudioBufferSize=80 AudioFillGaps=True AudioPreservePitch=False MemcardAPath= MemcardBPath= AgpCartAPath= AgpCartBPath= "
        "GCIFolderAPath= GCIFolderBPath= GCIFolderAPathOverride= GCIFolderBPathOverride= MemoryCardSize=-1 BBA_MAC= "
        "BBA_XLINK_IP=127.0.0.1 BBA_XLINK_CHAT_OSD=True BBA_BUILTIN_DNS=3.18.217.27 BBA_TAPSERVER_DESTINATION=/tmp/dolphin-tap "
        "MODEM_TAPSERVER_DESTINATION=/tmp/dolphin-modem-tap BBA_BUILTIN_IP= WiiSDCard=True WiiSDCardEnableFolderSync=False "
        "WiiSDCardFilesize=0 WiiKeyboard=False WiimoteContinuousScanning=False WiimoteAutoConnectAddresses= "
        "WiimoteEnableSpeaker=False WiimoteControllerInterface=False MMU=False PauseOnPanic=False SyncGPU=False "
        "SyncGpuMaxDistance=200000 SyncGpuMinDistance=-200000 SyncGpuOverclock=1.0 FastDiscSpeed=False LowDCBZHack=False "
        "FloatExceptions=False DivByZeroExceptions=False FPRF=False AccurateNaNs=False AccurateFmadds=True DisableICache=False "
        "EmulationSpeed=1.0 PrecisionFrameTiming=True Overclock=1.0 OverclockEnable=False VIOverclock=1.0 "
        "VIOverclockEnable=False RAMOverrideEnable=False GFXBackend= GPUDeterminismMode=auto OverrideBootIOS=-1 PerfMapDir= "
        "EnableCustomRTC=False AutoDiscChange=False WiiSDCardAllowWrites=True EnableSaveStates=False "
        "RealWiiRemoteRepeatReports=True EnableWiiLink=False WiiNusShopUrl= TriforceIPRedirections= "
        "WiimoteAudioRoutingEnabled=False GBAAudioRoutingEnabled=False "
    ),
    ("Dolphin.ini", "Display"): (
        "FullscreenDisplayRes=Auto Fullscreen=False RenderToMain=False RenderWindowXPos=-1 RenderWindowYPos=-1 "
        "RenderWindowWidth=640 RenderWindowHeight=480 RenderWindowAutoSize=False KeepWindowOnTop=False DisableScreenSaver=True "
    ),
    ("Dolphin.ini", "DSP"): (
        "DSPThread=False CaptureLog=False EnableJIT=True DumpAudio=False DumpAudioSilent=False DumpUCode=False Backend= "
        "Volume=100 Muted=False MuteOnDisabledSpeedLimit=False WASAPIDevice=default "
    ),
    ("Dolphin.ini", "General"): (
        "DumpPath= LoadPath= ResourcePackPath= NANDRootPath= WiiSDCardPath= WiiSDCardSyncFolder= WFSPath= ShowLag=False "
        "ShowFrameCount=False WirelessMac= SkylandersCollectionPath= EnablePlayTimeTracking=True "
    ),
    ("Dolphin.ini", "GBA"): (
        "BIOS= SavesPath= SavesInRomPath=False "
    ),
    ("Dolphin.ini", "Network"): (
        "SSLDumpRead=False SSLDumpWrite=False SSLVerifyCertificates=True SSLDumpRootCA=False SSLDumpPeerCert=False "
        "DumpBBA=False DumpAsPCAP=False NetworkTimeout=190 "
    ),
    ("Dolphin.ini", "Interface"): (
        "UseHighContrastTooltips=True UsePanicHandlers=True AbortOnPanicAlert=False OnScreenDisplayMessages=True "
        "SkipNKitWarning=False ConfirmStop=True LockCursor=False LanguageCode= ShowActiveTitle=True "
        "UseBuiltinTitleDatabase=True ThemeName= PauseOnFocusLost=False DebugModeEnabled=False "
    ),
    ("Dolphin.ini", "Settings"): (
        "OSDFontSize=13 "
    ),
    ("Dolphin.ini", "Analytics"): (
        "Enabled=False PermissionAsked=False "
    ),
    ("Dolphin.ini", "FifoPlayer"): (
        "LoopReplay=True EarlyMemoryUpdates=False "
    ),
    ("Dolphin.ini", "AutoUpdate"): (
        "UpdateTrack= "
    ),
    ("Dolphin.ini", "Input"): (
        "BackgroundInput=False "
    ),
    ("Dolphin.ini", "SDL_Hints"): (
        "SDL_JOYSTICK_ENHANCED_REPORTS= SDL_JOYSTICK_WGI= SDL_JOYSTICK_HIDAPI_PS5_PLAYER_LED= SDL_JOYSTICK_DIRECTINPUT= "
        "SDL_JOYSTICK_HIDAPI_COMBINE_JOY_CONS= SDL_JOYSTICK_HIDAPI_VERTICAL_JOY_CONS= "
    ),
    ("Dolphin.ini", "Debug"): (
        "JitOff=False JitLoadStoreOff=False JitLoadStorelXzOff=False JitLoadStorelwzOff=False JitLoadStorelbzxOff=False "
        "JitLoadStoreFloatingOff=False JitLoadStorePairedOff=False JitFloatingPointOff=False JitIntegerOff=False "
        "JitPairedOff=False JitSystemRegistersOff=False JitBranchOff=False JitRegisterCacheOff=False JitEnableProfiling=False "
    ),
    ("Dolphin.ini", "BluetoothPassthrough"): (
        "Enabled=False VID=-1 PID=-1 "
    ),
    ("Dolphin.ini", "USBPassthrough"): (
        "DisguisePlayStationAsWii=True Devices= "
    ),
    ("Dolphin.ini", "EmulatedUSBDevices"): (
        "EmulateSkylanderPortal=False EmulateInfinityBase=False EmulateWiiSpeak=False WiiSpeakMicrophone= WiiSpeakMuted=True "
        "WiiSpeakVolumeModifier=0 "
    ),
    ("GFX.ini", "Hardware"): (
        "VSync=False Adapter=0 "
    ),
    ("GFX.ini", "Settings"): (
        "wideScreenHack=False CustomAspectRatioWidth=1 CustomAspectRatioHeight=1 WidescreenHeuristicTransitionThreshold=3 "
        "WidescreenHeuristicAspectRatioSlop=0.11 WidescreenHeuristicStandardRatio=1.0 Crop=False CropCustom=False "
        "CropCustomLeft=0 CropCustomTop=0 CropCustomRight=0 CropCustomBottom=0 SafeTextureCacheColorSamples=128 ShowFPS=False "
        "ShowFTimes=False ShowVPS=False ShowVTimes=False ShowGraphs=False ShowSpeed=False ShowSpeedColors=True "
        "MovablePerformanceMetrics=False PerfSampWindowMS=1000 ShowNetPlayPing=False ShowNetPlayMessages=False "
        "LogRenderTimeToFile=False OverlayStats=False OverlayProjStats=False OverlayScissorStats=False "
        "ShowInternalResolution=False DumpTextures=False DumpMipTextures=True DumpBaseTextures=True "
        "TexturePNGCompressionLevel=6 HiresTextures=False CacheHiresTextures=False DumpEFBTarget=False DumpXFBTarget=False "
        "DumpFramesAsImages=False UseLossless=False DumpFormat=avi DumpCodec= DumpPixelFormat= DumpEncoder= DumpPath= "
        "BitrateKbps=25000 PNGCompressionLevel=6 EnableGPUTextureDecoding=False EnablePixelLighting=False FastDepthCalc=True "
        "MSAA=1 SSAA=False InternalResolution=1 MaxInternalResolution=12 TexFmtOverlayEnable=False TexFmtOverlayCenter=False "
        "WireFrame=False DisableFog=False BorderlessFullscreen=False EnableValidationLayer=False BackendMultithreading=True "
        "CommandBufferExecuteInterval=100 ShaderCache=True WaitForShadersBeforeStarting=False ShaderCompilerThreads=1 "
        "ShaderPrecompilerThreads=-1 SaveTextureCacheToState=True PreferVSForLinePointExpansion=False CPUCull=False "
        "ManuallyUploadBuffers=0 SWDumpObjects=False SWDumpTevStages=False SWDumpTevTexFetches=False PreferGLES=False "
        "EnableMods=False DriverLibName= VertexLoaderType=0 "
    ),
    ("GFX.ini", "Enhancements"): (
        "PostProcessingShader= ForceTrueColor=True DisableCopyFilter=True ArbitraryMipmapDetection=False "
        "ArbitraryMipmapDetectionThreshold=14.0 HDROutput=False "
    ),
    ("GFX.ini", "ColorCorrection"): (
        "CorrectColorSpace=False CorrectGamma=False GameGamma=2.35 SDRDisplayGammaSRGB=True SDRDisplayCustomGamma=2.2 "
        "HDRPaperWhiteNits=203.0 "
    ),
    ("GFX.ini", "Stereoscopy"): (
        "StereoPerEyeResolutionFull=False StereoDepth=20.0 StereoConvergencePercentage=100.0 StereoSwapEyes=False "
        "StereoConvergence=20.0 StereoEFBMonoDepth=False StereoDepthPercentage=100.0 "
    ),
    ("GFX.ini", "Hacks"): (
        "EFBAccessEnable=False EFBAccessDeferInvalidation=False EFBAccessTileSize=64 BBoxEnable=False ForceProgressive=True "
        "EFBToTextureEnable=True EFBToTextureClearByte=0 XFBToTextureEnable=True DisableCopyToVRAM=False DeferEFBCopies=True "
        "ImmediateXFBEnable=False CapImmediateXFB=False SkipDuplicateXFBs=True EarlyXFBOutput=True EFBScaledCopy=True "
        "EFBEmulateFormatChanges=False VertexRounding=False VISkip=False FastTextureSampling=True NoMipmapping=False "
    ),
    ("GFX.ini", "GameSpecific"): (
        "PerfQueriesEnable=False "
    ),
}
