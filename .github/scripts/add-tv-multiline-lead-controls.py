from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
s = ui.read_text()
old = '''    val tvSelectedLocalizationLeads = TV_LEAD_LOCALIZATIONS.firstOrNull { it.id == tvSelectedLocalizationId }?.leads.orEmpty()
    LaunchedEffect(tvSelectedLead) { preferenceStore.writeTvSelectedLead(tvSelectedLead) }
'''
new = '''    var tvLeadDisplayMode by rememberSaveable { mutableStateOf("standard") }
    val tvSelectedLocalizationLeads = TV_LEAD_LOCALIZATIONS.firstOrNull { it.id == tvSelectedLocalizationId }?.leads.orEmpty()
    val tvDisplayLeads = when {
        tvSelectedLocalizationLeads.isNotEmpty() -> tvSelectedLocalizationLeads
        tvLeadDisplayMode != "standard" -> leadsForDisplayMode(tvLeadDisplayMode)
        else -> emptyList()
    }
    LaunchedEffect(tvSelectedLead) { preferenceStore.writeTvSelectedLead(tvSelectedLead) }
'''
assert old in s
s = s.replace(old, new, 1)
old_call = '''            tvSelectedLocalizationLeads
        )
'''
assert old_call in s
s = s.replace(old_call, '''            tvDisplayLeads
        )
''', 1)
old = '''                    Row(
                        Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        FilterChip(
                            selected = tvShowAllLeads && tvSelectedLocalizationId.isBlank(),
                            onClick = {
                                tvSelectedLocalizationId = ""
                                tvShowAllLeads = true
                            },
                            label = { Text("12") }
                        )
                        allLeads.distinct().forEach { lead ->
                            FilterChip(
                                selected = !tvShowAllLeads && tvSelectedLocalizationId.isBlank() && tvSelectedLead == lead,
                                onClick = {
                                    tvSelectedLead = lead
                                    tvSelectedLocalizationId = ""
                                    tvShowAllLeads = false
                                },
                                label = { Text(lead) }
                            )
                        }
                    }
'''
new = '''                    Row(
                        Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        FilterChip(
                            selected = tvShowAllLeads && tvSelectedLocalizationId.isBlank() && tvLeadDisplayMode == "standard",
                            onClick = {
                                tvSelectedLocalizationId = ""
                                tvLeadDisplayMode = "standard"
                                tvShowAllLeads = true
                            },
                            modifier = Modifier.weight(1f).height(30.dp),
                            label = { Text("12", fontSize = 10.sp) }
                        )
                        FilterChip(
                            selected = tvShowAllLeads && tvSelectedLocalizationId.isBlank() && tvLeadDisplayMode == "right",
                            onClick = {
                                tvSelectedLocalizationId = ""
                                tvLeadDisplayMode = "right"
                                tvShowAllLeads = true
                            },
                            modifier = Modifier.weight(1f).height(30.dp),
                            label = { Text("Правые", fontSize = 10.sp) }
                        )
                        FilterChip(
                            selected = tvShowAllLeads && tvSelectedLocalizationId.isBlank() && tvLeadDisplayMode == "dorsal",
                            onClick = {
                                tvSelectedLocalizationId = ""
                                tvLeadDisplayMode = "dorsal"
                                tvShowAllLeads = true
                            },
                            modifier = Modifier.weight(1f).height(30.dp),
                            label = { Text("Дорс.", fontSize = 10.sp) }
                        )
                    }
                    allLeads.distinct().chunked(4).forEach { leadRow ->
                        Row(
                            Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(5.dp)
                        ) {
                            leadRow.forEach { lead ->
                                FilterChip(
                                    selected = !tvShowAllLeads && tvSelectedLocalizationId.isBlank() && tvLeadDisplayMode == "standard" && tvSelectedLead == lead,
                                    onClick = {
                                        tvSelectedLead = lead
                                        tvSelectedLocalizationId = ""
                                        tvLeadDisplayMode = "standard"
                                        tvShowAllLeads = false
                                    },
                                    modifier = Modifier.weight(1f).height(30.dp),
                                    label = { Text(lead, fontSize = 10.sp) }
                                )
                            }
                            repeat(4 - leadRow.size) { Spacer(Modifier.weight(1f)) }
                        }
                    }
'''
assert old in s
s = s.replace(old, new, 1)
old_loc = '''                                            tvSelectedLocalizationId = localization.id
                                            tvShowAllLeads = false
'''
assert old_loc in s
s = s.replace(old_loc, '''                                            tvSelectedLocalizationId = localization.id
                                            tvLeadDisplayMode = "standard"
                                            tvShowAllLeads = true
''', 1)
ui.write_text(s)

tv = root / "app/src/main/java/com/example/ecgsimulator/TvDisplayController.kt"
t = tv.read_text()
old = '''        LeadGrid(
            standardLeads, content.settings, content.running, content.style,
'''
new = '''        LeadGrid(
            selectedLeads.takeIf { it.size == 12 } ?: standardLeads,
            content.settings, content.running, content.style,
'''
assert old in t
t = t.replace(old, new, 1)
tv.write_text(t)
print("Applied multi-row TV lead selector and 12-lead right/dorsal TV layouts")
