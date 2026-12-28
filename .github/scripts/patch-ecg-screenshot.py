from pathlib import Path
import os
root = Path(os.environ['PROJECT_ROOT'])
p = root / 'app/src/main/java/com/example/ecgsimulator/EcgUi.kt'
s = p.read_text(encoding='utf-8')

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n < count:
        raise SystemExit(f'Expected at least {count} occurrence(s), found {n}: {old[:100]!r}')
    s = s.replace(old, new, count)

rep('import android.os.Bundle\n', '''import android.os.Bundle
import android.content.ContentValues
import android.graphics.Bitmap
import android.graphics.Canvas as AndroidCanvas
import android.os.Environment
import android.provider.MediaStore
import android.widget.Toast
''')
rep('import androidx.compose.ui.platform.LocalContext\n', '''import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.layout.positionInWindow
''')
rep('import androidx.compose.ui.unit.sp\n', 'import androidx.compose.ui.unit.sp\nimport kotlin.math.roundToInt\n')
rep('    val context = LocalContext.current\n', '''    val context = LocalContext.current
    val composeView = LocalView.current
    var screenshotTop by remember { mutableIntStateOf(-1) }
    var screenshotBottom by remember { mutableIntStateOf(-1) }
''')
rep('    var language by remember { mutableStateOf((preferences.getString("language", "Русский") ?: "Русский").takeIf { it in supportedLanguages } ?: "Русский") }\n', '''    var language by remember { mutableStateOf((preferences.getString("language", "Русский") ?: "Русский").takeIf { it in supportedLanguages } ?: "Русский") }
    val saveEcgImage = {
        val width = composeView.width
        val height = composeView.height
        val top = screenshotTop.coerceIn(0, height)
        val bottom = screenshotBottom.coerceIn(0, height)
        if (width > 0 && bottom > top) {
            runCatching {
                val full = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
                composeView.draw(AndroidCanvas(full))
                val cropped = Bitmap.createBitmap(full, 0, top, width, bottom - top)
                val stamp = java.text.SimpleDateFormat("yyyyMMdd_HHmmss", java.util.Locale.US).format(java.util.Date())
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, "ECG_$stamp.png")
                    put(MediaStore.Images.Media.MIME_TYPE, "image/png")
                    put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/ECG Simulator")
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
                val uri = context.contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                    ?: error("Не удалось создать файл изображения")
                context.contentResolver.openOutputStream(uri)?.use { output ->
                    check(cropped.compress(Bitmap.CompressFormat.PNG, 100, output))
                } ?: error("Не удалось записать изображение")
                values.clear()
                values.put(MediaStore.Images.Media.IS_PENDING, 0)
                context.contentResolver.update(uri, values, null, null)
                cropped.recycle()
                full.recycle()
                Toast.makeText(context, tr("ЭКГ сохранена в галерею", language), Toast.LENGTH_SHORT).show()
            }.onFailure {
                Toast.makeText(context, tr("Не удалось сохранить изображение", language), Toast.LENGTH_LONG).show()
            }
        } else {
            Toast.makeText(context, tr("Область ЭКГ ещё не готова", language), Toast.LENGTH_SHORT).show()
        }
    }
''')
rep('''    var showSaveDialog by remember { mutableStateOf(false) }
    var showLoadDialog by remember { mutableStateOf(false) }
''', '')
rep('''    var scenarioToDelete by remember { mutableStateOf<String?>(null) }
    var scenarioName by remember { mutableStateOf("") }
    var savedScenarios by remember { mutableStateOf(readScenarioStore(preferences).keys.sorted()) }
''', '')
rep('''                    onSettings = { parametersExpanded = !parametersExpanded },
                    onTv = {
''', '''                    onSettings = { parametersExpanded = !parametersExpanded },
                    onScreenshot = { saveEcgImage() },
                    onTv = {
''')
rep('''                BoxWithConstraints(Modifier.fillMaxWidth()) {
''', '''                BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {
                    val location = IntArray(2)
                    composeView.getLocationInWindow(location)
                    screenshotTop = (it.positionInWindow().y - location[1]).roundToInt()
                }) {
''')
rep('''                    Column(
                        Modifier.fillMaxWidth()
                            .background(Color(0xFF07131C), RoundedCornerShape(12.dp))
''', '''                    Column(
                        Modifier.fillMaxWidth().onGloballyPositioned {
                            val location = IntArray(2)
                            composeView.getLocationInWindow(location)
                            screenshotBottom = (it.positionInWindow().y + it.size.height - location[1]).roundToInt()
                        }
                            .background(Color(0xFF07131C), RoundedCornerShape(12.dp))
''')
old = '''                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
          OutlinedButton(onClick = { scenarioName = ""; showSaveDialog = true }, modifier = Modifier.weight(1f).height(35.dp), contentPadding = PaddingValues(horizontal = 7.dp, vertical = 0.dp)) {
              Text(tr("Сохранить сценарий", language), fontSize = 11.sp, maxLines = 1)
          }
          OutlinedButton(onClick = { showLoadDialog = true }, modifier = Modifier.weight(1f).height(35.dp), contentPadding = PaddingValues(horizontal = 7.dp, vertical = 0.dp), enabled = savedScenarios.isNotEmpty()) {
              Text(tr("Загрузить сценарий", language), fontSize = 11.sp, maxLines = 1)
          }
      }

'''
rep(old, '')
start = s.index('    if (showSaveDialog) {')
end = s.index('\n}\n\n@Composable\ninternal fun MonitorTopBar', start)
s = s[:start] + s[end:]
rep('''    onSettings: () -> Unit,
    onTv: () -> Unit,
''', '''    onSettings: () -> Unit,
    onScreenshot: () -> Unit,
    onTv: () -> Unit,
''')
old_tv = '''        TextButton(onClick = onTv, contentPadding = PaddingValues(horizontal = 2.dp, vertical = 0.dp), modifier = Modifier.height(30.dp)) {
            Text(if (tvMode) "TV ON" else "TV", fontSize = 10.sp, color = Color(0xFFB9D5E6), fontWeight = FontWeight.Bold)
        }
'''
rep(old_tv, '')
rep('''        }
    }
}

@Composable
internal fun PacingQuickControls''', '''        }
        FilledTonalButton(
            onClick = onScreenshot,
            modifier = Modifier.size(34.dp),
            contentPadding = PaddingValues(0.dp),
            colors = ButtonDefaults.filledTonalButtonColors(containerColor = Color(0xFF176B50), contentColor = Color.White),
            shape = CircleShape
        ) { Text("↓", fontSize = 20.sp, fontWeight = FontWeight.Bold) }
        TextButton(onClick = onTv, contentPadding = PaddingValues(horizontal = 2.dp, vertical = 0.dp), modifier = Modifier.height(30.dp)) {
            Text(if (tvMode) "TV ON" else "TV", fontSize = 10.sp, color = Color(0xFFB9D5E6), fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
internal fun PacingQuickControls''')
p.write_text(s, encoding='utf-8')
print('Added ECG + metric-card screenshot export and replaced scenario buttons.')
