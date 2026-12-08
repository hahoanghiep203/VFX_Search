# VFX Search Capture

Open **Window → VFX Search Capture** in Unreal Editor. The panel works in Edit Mode and exposes Scan, Export Metadata, Quick Capture, Full Capture, and Cancel. Use `/Game` for the whole project, a Content Browser folder such as `/Game/VFX/Systems`, or a package such as `/Game/VFX/Systems/NS_FireSmall`.

Quick Capture saves 8 time samples at 8 Hz from 2 angles at 256 × 256. Full Capture saves 40 time samples at 8 Hz from 8 angles at 512 × 512. Captures run in an isolated editor preview scene with a render-target camera. Each capture writes a separate run folder under `Saved/VFXCapture` by default. Cancel retains the images and metadata already written.

`manifest.json` records asset paths, dependencies, Niagara emitter modes and simulation targets, enabled renderer types, exposed parameter names and types, and per-sample image paths and bounds in centimeters. It also includes Cascade active particle counts or Niagara's reported per-emitter counts when available. GPU counts can lag simulation. Standalone Niagara emitters are exported as metadata.

Editor Utility Widget Blueprints can call the same functionality through **Get Editor Subsystem → VFXCaptureEditorSubsystem** and bind its progress and completion events. The capture and metadata export run entirely in Unreal C++.
