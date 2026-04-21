"""
Централизованный файл констант для всего проекта.
Все магические числа, строки и настройки вынесены сюда.
"""


class AppConstants:
    """Общие константы приложения."""

    APP_NAME = "Singularity"
    MODULE_NAME = "Image Viewer"
    WINDOW_TITLE_VIEWER = "Просмотр изображений"


class TrayConstants:
    """Константы системного трея."""

    TOOLTIP = "Singularity"
    MENU_OPEN = "open"
    MENU_EXIT = "exit"
    MENU_OPEN_TEXT = "Просмотр изображений"
    MENU_OPEN_TOOLTIP = "Открыть главное окно приложения"
    MENU_EXIT_TEXT = "Выход"
    MENU_EXIT_TOOLTIP = "Завершить работу приложения"


class UIConstants:
    """Константы пользовательского интерфейса."""

    PADDING = 10
    SPACING = 5
    BUTTON_HEIGHT = 30
    BUTTON_NAV_WIDTH = 40
    CORNER_RADIUS = 8

    # Tray animation
    TRAY_BLOB_COUNT = 2
    TRAY_PARTICLE_COUNT = 20
    TRAY_ANIMATION_INTERVAL = 50

    # Navigation button styles
    NAV_BUTTON_STYLE = """
        QPushButton {
            background-color: rgba(43, 43, 43, 0.6);
            color: #ffffff;
            border: none;
            font-size: 32px;
            font-family: "Segoe UI Symbol", "Arial Unicode MS";
            margin: 2px 0;
            min-height: calc(100% - 4px);
        }
        QPushButton:hover {
            background-color: rgba(76, 80, 82, 0.9);
        }
        QPushButton:pressed {
            background-color: rgba(45, 47, 48, 0.9);
        }
        QPushButton:disabled {
            background-color: rgba(43, 43, 43, 0.3);
            color: rgba(255, 255, 255, 0.3);
        }
    """

    # Tab titles
    TAB_REGULAR = "Обычные файлы"
    TAB_SYSTEM = "Системные файлы"
    TAB_TAX_XML = "Расчётные файлы"

    # Button labels
    BTN_SELECT = "Выбрать изображения"
    BTN_DELETE = "Удалить все изображения"
    BTN_PRINT = "Открыть для печати"
    BTN_PREV = "⟨"
    BTN_NEXT = "⟩"
    BTN_ROTATE_LEFT = "↺"
    BTN_ROTATE_RIGHT = "↻"
    BTN_INFO = "🛈"
    BTN_FIT = "⟲"

    # Status messages
    MSG_NO_IMAGES = "Нет изображений"
    MSG_PROCESSING = "Файлы обрабатываются..."
    MSG_PREPARING = "Подготовка к обработке..."
    MSG_CLICK_TO_VIEW = "Нажмите для просмотра списка файлов"


class FileConstants:
    """Константы для работы с файлами."""

    IMAGE_EXTENSIONS = (
        ".jpg", ".jpeg", ".png", ".gif", ".bmp",
        ".tiff", ".tif", ".webp", ".svg", ".ico",
        ".jfif", ".pjpeg", ".pjp", ".avif",
        ".heic", ".heif",
    )

    HEIC_EXTENSIONS = (".heic", ".heif")

    ARCHIVE_EXTENSIONS = (".zip", ".rar", ".tar", ".tar.gz")

    OFFICE_EXTENSIONS = (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp")

    SIGNATURE_EXTENSIONS = (".sig", ".p7s", ".p7m")

    HEIC_MAGIC_BYTES = (
        b"ftypheic", b"ftypmif1", b"ftyphevc",
        b"ftypheix", b"ftypmsf1",
    )

    PDF_MAGIC = b"%PDF-"
    JPEG_MAGIC = b"\xff\xd8\xff"
    PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
    GIF87_MAGIC = b"GIF87a"
    GIF89_MAGIC = b"GIF89a"
    BMP_MAGIC = b"BM"
    TIFF_LE_MAGIC = b"II*\x00"
    TIFF_BE_MAGIC = b"MM\x00*"
    GZIP_MAGIC = b"\x1f\x8b"
    ZIP_MAGIC = b"PK\x03\x04"
    BZ2_MAGIC = b"BZh"
    XML_DECLARATION = b"<?xml"

    UUID_PATTERN = r"[a-f0-9]{32}"

    FILE_DIALOG_FILTER = (
        "Files (*.png *.jpg *.jpeg *.bmp *.gif *.heic *.heif "
        "*.pdf *.zip *.rar *.tar *.tar.gz *.xml)"
    )

    TEMP_DIR_PREFIX = "image_viewer_temp"
    FNS_TEMP_PREFIX = "fns_zip_unpack_"
    FNS_CHECK_PREFIX = "fns_check_"

    HEIC_JPEG_QUALITY = 95
    PDF_RENDER_ZOOM = 2.0

    MAX_THREAD_WORKERS = 4


class TaxConstants:
    """Константы для работы с налоговыми документами."""

    KND_EDUCATION = "1151158"
    KND_MEDICAL = "1151156"
    KND_FITNESS = "1151160"
    KND_INSURANCE = "1151159"
    KND_PENSION = "1151157"

    SUPPORTED_KND_CODES = (
        KND_EDUCATION, KND_MEDICAL, KND_FITNESS,
        KND_INSURANCE, KND_PENSION,
    )

    KND_NAMES = {
        KND_EDUCATION: "Справка об оплате образовательных услуг",
        KND_MEDICAL: "Справка об оплате медицинских услуг",
        KND_FITNESS: "Справка об оплате физкультурно-оздоровительных услуг",
        KND_INSURANCE: "Справка об уплате страховых взносов",
        KND_PENSION: "Справка об уплате пенсионных взносов",
    }

    DOCUMENT_TYPE_CODES = {
        "21": "Паспорт гражданина РФ",
        "10": "Паспорт иностранного гражданина",
        "22": "Загранпаспорт гражданина РФ",
        "12": "Вид на жительство",
        "15": "Разрешение на временное проживание",
        "91": "Иные документы",
    }

    # XML element names for payment types
    XML_EDUCATION_PAYMENT = "СпрОплОбрУсл"
    XML_MEDICAL_PAYMENT = "СпрОплМедУсл"
    XML_FITNESS_PAYMENT = "СпрОплФизУсл"
    XML_INSURANCE_PAYMENT = "СпрУплСтрВзн"
    XML_PENSION_PAYMENT = "СпрУплПенсВзн"

    PAYMENT_ELEMENTS = (
        XML_EDUCATION_PAYMENT, XML_MEDICAL_PAYMENT,
        XML_FITNESS_PAYMENT, XML_INSURANCE_PAYMENT,
        XML_PENSION_PAYMENT,
    )

    PACKAGE_DESCRIPTION_FILE = "packagedescription.xml"


class ViewerConstants:
    """Константы для просмотрщика изображений."""

    ZOOM_FACTOR = 1.15
    MIN_ZOOM = 0.1
    MAX_ZOOM = 10.0

    CANVAS_MIN_ZOOM = 0.1
    CANVAS_MAX_ZOOM = 5.0

    ROTATION_STEP = 90
    ROTATION_FULL = 360


class TemplateConstants:
    """Константы для шаблонов XML."""

    DEFAULT_FONT_FAMILY = "Times New Roman"
    DEFAULT_FONT_SIZE = 12
    DEFAULT_LETTER_SPACING = 1.9
    DEFAULT_LINE_HEIGHT = 1.0
    DEFAULT_TEXT_INDENT = 0.0
    DEFAULT_HORIZONTAL_ALIGN = "Слева"
    DEFAULT_VERTICAL_ALIGN = "Центр"

    FONT_SIZE_APPROXIMATION = 0.6

    COMMON_FONTS = [
        "Times New Roman", "Arial", "Calibri",
        "Courier New", "Verdana", "Helvetica",
    ]

    MAX_HISTORY = 50
    RESIZE_HANDLE_SIZE = 8
    MIN_FIELD_SIZE = 10

    PREVIEW_UPDATE_DELAY = 50




class GradientColors:
    """Цвета для градиентов UI."""

    SPLASH_START = (20, 30, 80)
    SPLASH_END = (80, 20, 100)
    TEXT_START = (255, 255, 255, 255)
    TEXT_END = (200, 220, 255, 255)
    SHADOW = (0, 0, 0, 120)
    FALLBACK_BG = (40, 40, 80)
