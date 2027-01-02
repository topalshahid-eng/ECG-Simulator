from pathlib import Path

root = Path('source-project')
localization = root / 'app/src/main/java/com/example/ecgsimulator/EcgLocalization.kt'
source = localization.read_text(encoding='utf-8')
anchor = '        "Без дополнительного морфологического шаблона" to listOf("No additional morphology pattern", "Əlavə morfoloji şablon yoxdur", "დამატებითი მორფოლოგიური ნიმუში არ არის")'
entries = [
("Сбросить параметры", "Reset parameters", "Parametrləri sıfırla", "პარამეტრების განულება"),
("Подключение к телевизору", "Connect to TV", "Televizora qoşulma", "ტელევიზორთან დაკავშირება"),
("Выберите способ подключения. После подключения вернитесь в ECG Simulator — режим ТВ останется включённым.", "Choose a connection method. After connecting, return to ECG Simulator — TV mode will remain enabled.", "Qoşulma üsulunu seçin. Qoşulduqdan sonra ECG Simulator-a qayıdın — TV rejimi aktiv qalacaq.", "აირჩიეთ დაკავშირების მეთოდი. დაკავშირების შემდეგ დაბრუნდით ECG Simulator-ში — TV რეჟიმი ჩართული დარჩება."),
("1. Samsung Smart View: откройте панель быстрых настроек телефона и выберите Smart View.", "1. Samsung Smart View: open your phone quick settings and select Smart View.", "1. Samsung Smart View: telefonda sürətli parametrlər panelini açın və Smart View seçin.", "1. Samsung Smart View: გახსენით ტელეფონის სწრაფი პარამეტრები და აირჩიეთ Smart View."),
("2. Другие телевизоры: откройте настройки трансляции экрана и выберите телевизор.", "2. Other TVs: open screen-casting settings and select your TV.", "2. Digər televizorlar: ekran ötürülməsi parametrlərini açın və televizoru seçin.", "2. სხვა ტელევიზორები: გახსენით ეკრანის ტრანსლაციის პარამეტრები და აირჩიეთ ტელევიზორი."),
("Настройки трансляции", "Cast settings", "Yayım parametrləri", "ტრანსლაციის პარამეტრები"),
("Остаться в приложении", "Stay in app", "Tətbiqdə qal", "აპლიკაციაში დარჩენა"),
("ЭКГ сохранена в галерею", "ECG saved to gallery", "EKQ qalereyada saxlanıldı", "ECG შენახულია გალერეაში"),
("Не удалось сохранить изображение", "Could not save image", "Şəkli saxlamaq mümkün olmadı", "სურათის შენახვა ვერ მოხერხდა"),
("Область ЭКГ ещё не готова", "ECG area is not ready yet", "EKQ sahəsi hələ hazır deyil", "ECG-ის არე ჯერ მზად არ არის"),
("Важное предупреждение", "Important warning", "Vacib xəbərdarlıq", "მნიშვნელოვანი გაფრთხილება"),
("ЧСС  •  bpm", "HR  •  bpm", "ÜVS  •  bpm", "HR  •  bpm"),
("Выбор отведений в телевизоре", "TV lead selection", "TV-də aparmaların seçimi", "TV განხრების არჩევა"),
("Блокады", "Blocks", "Blokadalar", "ბლოკადები"),
("Сценарии", "Scenarios", "Ssenarilər", "სცენარები"),
("Двойное нажатие — вернуться к 12 отведениям", "Double-tap to return to the 12 leads", "12 aparmaya qayıtmaq üçün iki dəfə toxunun", "12 განხრაზე დასაბრუნებლად ორჯერ შეეხეთ"),
]
if anchor not in source:
    raise SystemExit('Localization insertion anchor missing')
if '"Сбросить параметры" to listOf(' not in source:
    additions = ''.join(f'        "{ru}" to listOf("{en}", "{az}", "{ka}"),\n' for ru, en, az, ka in entries)
    source = source.replace(anchor, anchor + ',' + chr(10) + additions)
localization.write_text(source, encoding='utf-8')

test_file = root / 'app/src/test/java/com/example/ecgsimulator/EcgLocalizationCompletenessTest.kt'
test = test_file.read_text(encoding='utf-8')
method = r'''
    @Test
    fun everyDirectTranslationCallSiteHasTranslationsForAllSupportedLanguages() {
        val sourceRoot = java.nio.file.Paths.get("src/main/java/com/example/ecgsimulator")
        val pattern = Regex("\\btr\\(\\s*\"((?:\\\\.|[^\"\\\\])*)\"\\s*,\\s*language\\s*\\)")
        val phrases = mutableSetOf<String>()
        java.nio.file.Files.walk(sourceRoot).use { paths ->
            paths.filter { java.nio.file.Files.isRegularFile(it) && it.toString().endsWith(".kt") }
                .forEach { path ->
                    pattern.findAll(String(java.nio.file.Files.readAllBytes(path), java.nio.charset.StandardCharsets.UTF_8)).forEach { phrases.add(it.groupValues[1]) }
                }
        }
        val missing = phrases.flatMap { phrase ->
            listOf("English", "Azərbaycan dili", "ქართული").filter { tr(phrase, it) == phrase }
                .map { "$it: $phrase" }
        }.toSet()
        assertTrue("Untranslated direct tr() call sites: ${missing.joinToString()}", missing.isEmpty())
    }
'''
if 'everyDirectTranslationCallSiteHasTranslationsForAllSupportedLanguages' not in test:
    test = test.rsplit('}', 1)[0] + method + '\n}\n'
test_file.write_text(test, encoding='utf-8')

gradle = root / 'app/build.gradle.kts'
gs = gradle.read_text(encoding='utf-8')
if 'versionCode = 377' not in gs or 'versionName = "1.1.267"' not in gs:
    raise SystemExit('Expected 1.1.267 version metadata not found')
gradle.write_text(gs.replace('versionCode = 377', 'versionCode = 378').replace('versionName = "1.1.267"', 'versionName = "1.1.268"'), encoding='utf-8')
print('Added 16 translations and direct-call-site completeness test; version 1.1.268.')
