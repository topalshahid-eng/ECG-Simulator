# ECG Simulator 1.1.206

- Enables the existing complete AV block + bundle branch block conduction scenario.
- Routes it through the existing complete-AV-block timing model and wide-QRS pathway.
- Adds a focused regression test for adapter availability, selection persistence, independent ventricular rate, and wide QRS classification.
- Preserves the six scenario groups, all catalogue entries, and the 1.1.205 fullscreen 4×3 layout.


Build script anchor corrected; rerun CI on this revision.

Validation script corrected; rerun CI.

Adapter patch now updates all three registry/runtime occurrences exactly once.
