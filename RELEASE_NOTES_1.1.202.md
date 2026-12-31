# ECG Simulator 1.1.202

## Unified information and settings dialog

- Keep the existing **i** button as the single entry point for information and auxiliary controls.
- Add three sections inside that one popup: **Информация**, **Параметры**, and **Карточки**.
- Route the existing top-bar settings button directly to **Параметры** in the same popup.
- Route the metric-card settings control directly to **Карточки** in the same popup.
- Preserve all existing metric choices, selection persistence, parameter sliders, reset behavior, interval assessment, and pacemaker settings.
- Keep pacemaker quick controls and status inside the information section of the same popup.
- Keep the popup internally scrollable; remove the separate metric-picker and parameter dialog shells.
- Do not change ECG waveform generation, scenario selection/model logic, simulation clock, calibration, or the six scenario groups.

## Version

- versionName: 1.1.202
- versionCode: 312
- Source baseline: 1.1.201 (versionCode 311)

This release is not considered device-confirmed until installed and checked on the Samsung A23.
