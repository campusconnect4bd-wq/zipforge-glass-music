import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ANDROID_NS = "http://schemas.android.com/apk/res/android"
TOOLS_NS = "http://schemas.android.com/tools"
ET.register_namespace("android", ANDROID_NS)
ET.register_namespace("tools", TOOLS_NS)
ET.register_namespace("app", "http://schemas.android.com/apk/res-auto")

STATE_PATH = "/tmp/zipforge_autoheal_state.json"
INIT_GRADLE_PATH = os.path.expanduser("~/.gradle/init.d/zipforge-autoheal.gradle")
GRADLE_PROPS_PATH = os.path.expanduser("~/.gradle/gradle.properties")

SYMBOL_IMPORTS = {
    "Modifier": "androidx.compose.ui.Modifier",
    "Color": "androidx.compose.ui.graphics.Color",
    "Brush": "androidx.compose.ui.graphics.Brush",
    "dp": "androidx.compose.ui.unit.dp",
    "sp": "androidx.compose.ui.unit.sp",
    "Arrangement": "androidx.compose.foundation.layout.Arrangement",
    "Alignment": "androidx.compose.ui.Alignment",
    "Box": "androidx.compose.foundation.layout.Box",
    "Column": "androidx.compose.foundation.layout.Column",
    "Row": "androidx.compose.foundation.layout.Row",
    "Spacer": "androidx.compose.foundation.layout.Spacer",
    "PaddingValues": "androidx.compose.foundation.layout.PaddingValues",
    "WindowInsets": "androidx.compose.foundation.layout.WindowInsets",
    "fillMaxSize": "androidx.compose.foundation.layout.fillMaxSize",
    "fillMaxWidth": "androidx.compose.foundation.layout.fillMaxWidth",
    "fillMaxHeight": "androidx.compose.foundation.layout.fillMaxHeight",
    "padding": "androidx.compose.foundation.layout.padding",
    "size": "androidx.compose.foundation.layout.size",
    "width": "androidx.compose.foundation.layout.width",
    "height": "androidx.compose.foundation.layout.height",
    "heightIn": "androidx.compose.foundation.layout.heightIn",
    "widthIn": "androidx.compose.foundation.layout.widthIn",
    "weight": "androidx.compose.foundation.layout.weight",
    "imePadding": "androidx.compose.foundation.layout.imePadding",
    "navigationBarsPadding": "androidx.compose.foundation.layout.navigationBarsPadding",
    "statusBarsPadding": "androidx.compose.foundation.layout.statusBarsPadding",
    "systemBarsPadding": "androidx.compose.foundation.layout.systemBarsPadding",
    "clickable": "androidx.compose.foundation.clickable",
    "background": "androidx.compose.foundation.background",
    "border": "androidx.compose.foundation.border",
    "clip": "androidx.compose.ui.draw.clip",
    "alpha": "androidx.compose.ui.draw.alpha",
    "verticalScroll": "androidx.compose.foundation.verticalScroll",
    "horizontalScroll": "androidx.compose.foundation.horizontalScroll",
    "rememberScrollState": "androidx.compose.foundation.rememberScrollState",
    "LazyColumn": "androidx.compose.foundation.lazy.LazyColumn",
    "LazyRow": "androidx.compose.foundation.lazy.LazyRow",
    "items": "androidx.compose.foundation.lazy.items",
    "itemsIndexed": "androidx.compose.foundation.lazy.itemsIndexed",
    "Image": "androidx.compose.foundation.Image",
    "Canvas": "androidx.compose.foundation.Canvas",
    "CircleShape": "androidx.compose.foundation.shape.CircleShape",
    "RoundedCornerShape": "androidx.compose.foundation.shape.RoundedCornerShape",
    "KeyboardOptions": "androidx.compose.foundation.text.KeyboardOptions",
    "KeyboardActions": "androidx.compose.foundation.text.KeyboardActions",
    "ImeAction": "androidx.compose.ui.text.input.ImeAction",
    "KeyboardType": "androidx.compose.ui.text.input.KeyboardType",
    "PasswordVisualTransformation": "androidx.compose.ui.text.input.PasswordVisualTransformation",
    "VisualTransformation": "androidx.compose.ui.text.input.VisualTransformation",
    "remember": "androidx.compose.runtime.remember",
    "mutableStateOf": "androidx.compose.runtime.mutableStateOf",
    "mutableIntStateOf": "androidx.compose.runtime.mutableIntStateOf",
    "mutableLongStateOf": "androidx.compose.runtime.mutableLongStateOf",
    "mutableFloatStateOf": "androidx.compose.runtime.mutableFloatStateOf",
    "mutableStateListOf": "androidx.compose.runtime.mutableStateListOf",
    "mutableStateMapOf": "androidx.compose.runtime.mutableStateMapOf",
    "LaunchedEffect": "androidx.compose.runtime.LaunchedEffect",
    "DisposableEffect": "androidx.compose.runtime.DisposableEffect",
    "SideEffect": "androidx.compose.runtime.SideEffect",
    "derivedStateOf": "androidx.compose.runtime.derivedStateOf",
    "getValue": "androidx.compose.runtime.getValue",
    "setValue": "androidx.compose.runtime.setValue",
    "rememberCoroutineScope": "androidx.compose.runtime.rememberCoroutineScope",
    "collectAsState": "androidx.compose.runtime.collectAsState",
    "Composable": "androidx.compose.runtime.Composable",
    "LocalContext": "androidx.compose.ui.platform.LocalContext",
    "LocalHapticFeedback": "androidx.compose.ui.platform.LocalHapticFeedback",
    "LocalClipboardManager": "androidx.compose.ui.platform.LocalClipboardManager",
    "LocalSoftwareKeyboardController": "androidx.compose.ui.platform.LocalSoftwareKeyboardController",
    "LocalFocusManager": "androidx.compose.ui.platform.LocalFocusManager",
    "LocalDensity": "androidx.compose.ui.platform.LocalDensity",
    "FontWeight": "androidx.compose.ui.text.font.FontWeight",
    "FontStyle": "androidx.compose.ui.text.font.FontStyle",
    "TextAlign": "androidx.compose.ui.text.style.TextAlign",
    "TextOverflow": "androidx.compose.ui.text.style.TextOverflow",
    "TextDecoration": "androidx.compose.ui.text.style.TextDecoration",
    "TextStyle": "androidx.compose.ui.text.TextStyle",
    "AnnotatedString": "androidx.compose.ui.text.AnnotatedString",
    "SpanStyle": "androidx.compose.ui.text.SpanStyle",
    "buildAnnotatedString": "androidx.compose.ui.text.buildAnnotatedString",
    "withStyle": "androidx.compose.ui.text.withStyle",
    "ContentScale": "androidx.compose.ui.layout.ContentScale",
    "painterResource": "androidx.compose.ui.res.painterResource",
    "stringResource": "androidx.compose.ui.res.stringResource",
    "colorResource": "androidx.compose.ui.res.colorResource",
    "Offset": "androidx.compose.ui.geometry.Offset",
    "Size": "androidx.compose.ui.geometry.Size",
    "Path": "androidx.compose.ui.graphics.Path",
    "Stroke": "androidx.compose.ui.graphics.drawscope.Stroke",
    "Icons": "androidx.compose.material.icons.Icons",
    "MaterialTheme": "androidx.compose.material3.MaterialTheme",
    "Scaffold": "androidx.compose.material3.Scaffold",
    "Surface": "androidx.compose.material3.Surface",
    "Card": "androidx.compose.material3.Card",
    "CardDefaults": "androidx.compose.material3.CardDefaults",
    "ElevatedCard": "androidx.compose.material3.ElevatedCard",
    "OutlinedCard": "androidx.compose.material3.OutlinedCard",
    "Button": "androidx.compose.material3.Button",
    "ButtonDefaults": "androidx.compose.material3.ButtonDefaults",
    "OutlinedButton": "androidx.compose.material3.OutlinedButton",
    "FilledTonalButton": "androidx.compose.material3.FilledTonalButton",
    "TextButton": "androidx.compose.material3.TextButton",
    "IconButton": "androidx.compose.material3.IconButton",
    "IconButtonDefaults": "androidx.compose.material3.IconButtonDefaults",
    "FloatingActionButton": "androidx.compose.material3.FloatingActionButton",
    "ExtendedFloatingActionButton": "androidx.compose.material3.ExtendedFloatingActionButton",
    "SmallFloatingActionButton": "androidx.compose.material3.SmallFloatingActionButton",
    "Text": "androidx.compose.material3.Text",
    "Icon": "androidx.compose.material3.Icon",
    "OutlinedTextField": "androidx.compose.material3.OutlinedTextField",
    "TextField": "androidx.compose.material3.TextField",
    "TextFieldDefaults": "androidx.compose.material3.TextFieldDefaults",
    "OutlinedTextFieldDefaults": "androidx.compose.material3.OutlinedTextFieldDefaults",
    "TopAppBar": "androidx.compose.material3.TopAppBar",
    "CenterAlignedTopAppBar": "androidx.compose.material3.CenterAlignedTopAppBar",
    "LargeTopAppBar": "androidx.compose.material3.LargeTopAppBar",
    "MediumTopAppBar": "androidx.compose.material3.MediumTopAppBar",
    "TopAppBarDefaults": "androidx.compose.material3.TopAppBarDefaults",
    "NavigationBar": "androidx.compose.material3.NavigationBar",
    "NavigationBarItem": "androidx.compose.material3.NavigationBarItem",
    "NavigationDrawerItem": "androidx.compose.material3.NavigationDrawerItem",
    "ModalNavigationDrawer": "androidx.compose.material3.ModalNavigationDrawer",
    "AlertDialog": "androidx.compose.material3.AlertDialog",
    "ModalBottomSheet": "androidx.compose.material3.ModalBottomSheet",
    "rememberModalBottomSheetState": "androidx.compose.material3.rememberModalBottomSheetState",
    "Switch": "androidx.compose.material3.Switch",
    "Checkbox": "androidx.compose.material3.Checkbox",
    "RadioButton": "androidx.compose.material3.RadioButton",
    "Slider": "androidx.compose.material3.Slider",
    "LinearProgressIndicator": "androidx.compose.material3.LinearProgressIndicator",
    "CircularProgressIndicator": "androidx.compose.material3.CircularProgressIndicator",
    "HorizontalDivider": "androidx.compose.material3.HorizontalDivider",
    "VerticalDivider": "androidx.compose.material3.VerticalDivider",
    "Divider": "androidx.compose.material3.HorizontalDivider as Divider",
    "FilterChip": "androidx.compose.material3.FilterChip",
    "AssistChip": "androidx.compose.material3.AssistChip",
    "SuggestionChip": "androidx.compose.material3.SuggestionChip",
    "InputChip": "androidx.compose.material3.InputChip",
    "SnackbarHost": "androidx.compose.material3.SnackbarHost",
    "SnackbarHostState": "androidx.compose.material3.SnackbarHostState",
    "SnackbarDuration": "androidx.compose.material3.SnackbarDuration",
    "Tab": "androidx.compose.material3.Tab",
    "TabRow": "androidx.compose.material3.TabRow",
    "ScrollableTabRow": "androidx.compose.material3.ScrollableTabRow",
    "DropdownMenu": "androidx.compose.material3.DropdownMenu",
    "DropdownMenuItem": "androidx.compose.material3.DropdownMenuItem",
    "ExposedDropdownMenuBox": "androidx.compose.material3.ExposedDropdownMenuBox",
    "MenuAnchorType": "androidx.compose.material3.MenuAnchorType",
    "Badge": "androidx.compose.material3.Badge",
    "BadgedBox": "androidx.compose.material3.BadgedBox",
    "AnimatedVisibility": "androidx.compose.animation.AnimatedVisibility",
    "AnimatedContent": "androidx.compose.animation.AnimatedContent",
    "Crossfade": "androidx.compose.animation.Crossfade",
    "fadeIn": "androidx.compose.animation.fadeIn",
    "fadeOut": "androidx.compose.animation.fadeOut",
    "slideInVertically": "androidx.compose.animation.slideInVertically",
    "slideOutVertically": "androidx.compose.animation.slideOutVertically",
    "animateColorAsState": "androidx.compose.animation.animateColorAsState",
    "animateFloatAsState": "androidx.compose.animation.core.animateFloatAsState",
    "tween": "androidx.compose.animation.core.tween",
    "Toast": "android.widget.Toast",
    "Intent": "android.content.Intent",
    "Uri": "android.net.Uri",
    "Context": "android.content.Context",
    "Build": "android.os.Build",
    "Log": "android.util.Log",
    "Handler": "android.os.Handler",
    "Looper": "android.os.Looper",
    "Dispatchers": "kotlinx.coroutines.Dispatchers",
    "CoroutineScope": "kotlinx.coroutines.CoroutineScope",
    "launch": "kotlinx.coroutines.launch",
    "async": "kotlinx.coroutines.async",
    "withContext": "kotlinx.coroutines.withContext",
    "delay": "kotlinx.coroutines.delay",
    "Flow": "kotlinx.coroutines.flow.Flow",
    "StateFlow": "kotlinx.coroutines.flow.StateFlow",
    "MutableStateFlow": "kotlinx.coroutines.flow.MutableStateFlow",
    "SharedFlow": "kotlinx.coroutines.flow.SharedFlow",
    "MutableSharedFlow": "kotlinx.coroutines.flow.MutableSharedFlow",
    "asStateFlow": "kotlinx.coroutines.flow.asStateFlow",
    "rememberLauncherForActivityResult": "androidx.activity.compose.rememberLauncherForActivityResult",
    "ActivityResultContracts": "androidx.activity.result.contract.ActivityResultContracts",
    "ComponentActivity": "androidx.activity.ComponentActivity",
    "setContent": "androidx.activity.compose.setContent",
    "enableEdgeToEdge": "androidx.activity.enableEdgeToEdge",
    "LocalLifecycleOwner": "androidx.lifecycle.compose.LocalLifecycleOwner",
    "collectAsStateWithLifecycle": "androidx.lifecycle.compose.collectAsStateWithLifecycle",
    "rememberSaveable": "androidx.compose.runtime.saveable.rememberSaveable",
    "SmallTopAppBar": "androidx.compose.material3.TopAppBar as SmallTopAppBar",
    "FlowRow": "androidx.compose.foundation.layout.FlowRow",
    "FlowColumn": "androidx.compose.foundation.layout.FlowColumn",
    "LazyVerticalGrid": "androidx.compose.foundation.lazy.grid.LazyVerticalGrid",
    "LazyHorizontalGrid": "androidx.compose.foundation.lazy.grid.LazyHorizontalGrid",
    "GridCells": "androidx.compose.foundation.lazy.grid.GridCells",
    "HorizontalPager": "androidx.compose.foundation.pager.HorizontalPager",
    "VerticalPager": "androidx.compose.foundation.pager.VerticalPager",
    "rememberPagerState": "androidx.compose.foundation.pager.rememberPagerState",
    "TextFieldValue": "androidx.compose.ui.text.input.TextFieldValue",
    "TextRange": "androidx.compose.ui.text.TextRange",
    "animateDpAsState": "androidx.compose.animation.core.animateDpAsState",
    "animateIntAsState": "androidx.compose.animation.core.animateIntAsState",
    "spring": "androidx.compose.animation.core.spring",
    "Spring": "androidx.compose.animation.core.Spring",
    "infiniteRepeatable": "androidx.compose.animation.core.infiniteRepeatable",
    "rememberInfiniteTransition": "androidx.compose.animation.core.rememberInfiniteTransition",
    "animateFloat": "androidx.compose.animation.core.animateFloat",
    "RepeatMode": "androidx.compose.animation.core.RepeatMode",
    "LinearEasing": "androidx.compose.animation.core.LinearEasing",
    "animateContentSize": "androidx.compose.animation.animateContentSize",
    "clipToBounds": "androidx.compose.ui.draw.clipToBounds",
    "shadow": "androidx.compose.ui.draw.shadow",
    "offset": "androidx.compose.foundation.layout.offset",
    "aspectRatio": "androidx.compose.foundation.layout.aspectRatio",
    "IntrinsicSize": "androidx.compose.foundation.layout.IntrinsicSize",
    "LocalUriHandler": "androidx.compose.ui.platform.LocalUriHandler",
    "LocalConfiguration": "androidx.compose.ui.platform.LocalConfiguration",
    "HapticFeedbackType": "androidx.compose.ui.hapticfeedback.HapticFeedbackType",
    "FocusRequester": "androidx.compose.ui.focus.FocusRequester",
    "focusRequester": "androidx.compose.ui.focus.focusRequester",
    "combinedClickable": "androidx.compose.foundation.combinedClickable",
    "selectable": "androidx.compose.foundation.selection.selectable",
    "toggleable": "androidx.compose.foundation.selection.toggleable",
    "NavHost": "androidx.navigation.compose.NavHost",
    "composable": "androidx.navigation.compose.composable",
    "rememberNavController": "androidx.navigation.compose.rememberNavController",
    "NavController": "androidx.navigation.NavController",
    "NavHostController": "androidx.navigation.NavHostController",
    "ViewModel": "androidx.lifecycle.ViewModel",
    "viewModel": "androidx.lifecycle.viewmodel.compose.viewModel",
    "viewModelScope": "androidx.lifecycle.viewModelScope",
    "coroutineScope": "kotlinx.coroutines.coroutineScope",
    "update": "kotlinx.coroutines.flow.update",
    "combine": "kotlinx.coroutines.flow.combine",
    "stateIn": "kotlinx.coroutines.flow.stateIn",
    "SharingStarted": "kotlinx.coroutines.flow.SharingStarted",
    "UUID": "java.util.UUID",
    "SimpleDateFormat": "java.text.SimpleDateFormat",
    "Date": "java.util.Date",
    "Locale": "java.util.Locale",
    "Calendar": "java.util.Calendar",
    "JSONObject": "org.json.JSONObject",
    "JSONArray": "org.json.JSONArray",
    "Bitmap": "android.graphics.Bitmap",
    "BitmapFactory": "android.graphics.BitmapFactory",
    "ContextCompat": "androidx.core.content.ContextCompat",
    "PackageManager": "android.content.pm.PackageManager",
    "Manifest": "android.Manifest",
    "VibrationEffect": "android.os.VibrationEffect",
    "Vibrator": "android.os.Vibrator",
    "WindowCompat": "androidx.core.view.WindowCompat",
    "SystemClock": "android.os.SystemClock",
    "OptIn": "kotlin.OptIn",
    "ExperimentalMaterial3Api": "androidx.compose.material3.ExperimentalMaterial3Api",
    "ExperimentalFoundationApi": "androidx.compose.foundation.ExperimentalFoundationApi",
    "ExperimentalLayoutApi": "androidx.compose.foundation.layout.ExperimentalLayoutApi",
    "ExperimentalAnimationApi": "androidx.compose.animation.ExperimentalAnimationApi",
    "first": "kotlinx.coroutines.flow.first",
    "firstOrNull": "kotlinx.coroutines.flow.firstOrNull",
    "collect": "kotlinx.coroutines.flow.collect",
    "collectLatest": "kotlinx.coroutines.flow.collectLatest",
    "distinctUntilChanged": "kotlinx.coroutines.flow.distinctUntilChanged",
    "debounce": "kotlinx.coroutines.flow.debounce",
    "flowOn": "kotlinx.coroutines.flow.flowOn",
    "flow": "kotlinx.coroutines.flow.flow",
    "flowOf": "kotlinx.coroutines.flow.flowOf",
    "asSharedFlow": "kotlinx.coroutines.flow.asSharedFlow",
    "flatMapLatest": "kotlinx.coroutines.flow.flatMapLatest",
    "mapLatest": "kotlinx.coroutines.flow.mapLatest",
    "onEach": "kotlinx.coroutines.flow.onEach",
    "callbackFlow": "kotlinx.coroutines.flow.callbackFlow",
    "awaitClose": "kotlinx.coroutines.channels.awaitClose",
    "SupervisorJob": "kotlinx.coroutines.SupervisorJob",
    "Job": "kotlinx.coroutines.Job",
    "withTimeout": "kotlinx.coroutines.withTimeout",
    "withTimeoutOrNull": "kotlinx.coroutines.withTimeoutOrNull",
    "runBlocking": "kotlinx.coroutines.runBlocking",
    "BackHandler": "androidx.activity.compose.BackHandler",
    "rememberLazyListState": "androidx.compose.foundation.lazy.rememberLazyListState",
    "rememberLazyGridState": "androidx.compose.foundation.lazy.grid.rememberLazyGridState",
    "rememberDrawerState": "androidx.compose.material3.rememberDrawerState",
    "DrawerValue": "androidx.compose.material3.DrawerValue",
    "ModalDrawerSheet": "androidx.compose.material3.ModalDrawerSheet",
    "NavigationRail": "androidx.compose.material3.NavigationRail",
    "NavigationRailItem": "androidx.compose.material3.NavigationRailItem",
    "ListItem": "androidx.compose.material3.ListItem",
    "ListItemDefaults": "androidx.compose.material3.ListItemDefaults",
    "SegmentedButton": "androidx.compose.material3.SegmentedButton",
    "SingleChoiceSegmentedButtonRow": "androidx.compose.material3.SingleChoiceSegmentedButtonRow",
    "MultiChoiceSegmentedButtonRow": "androidx.compose.material3.MultiChoiceSegmentedButtonRow",
    "SearchBar": "androidx.compose.material3.SearchBar",
    "DatePicker": "androidx.compose.material3.DatePicker",
    "DatePickerDialog": "androidx.compose.material3.DatePickerDialog",
    "rememberDatePickerState": "androidx.compose.material3.rememberDatePickerState",
    "TimePicker": "androidx.compose.material3.TimePicker",
    "rememberTimePickerState": "androidx.compose.material3.rememberTimePickerState",
    "FontFamily": "androidx.compose.ui.text.font.FontFamily",
    "Font": "androidx.compose.ui.text.font.Font",
    "ImageVector": "androidx.compose.ui.graphics.vector.ImageVector",
    "SolidColor": "androidx.compose.ui.graphics.SolidColor",
    "ColorFilter": "androidx.compose.ui.graphics.ColorFilter",
    "BlendMode": "androidx.compose.ui.graphics.BlendMode",
    "StrokeCap": "androidx.compose.ui.graphics.StrokeCap",
    "StrokeJoin": "androidx.compose.ui.graphics.StrokeJoin",
    "asImageBitmap": "androidx.compose.ui.graphics.asImageBitmap",
    "toArgb": "androidx.compose.ui.graphics.toArgb",
    "wrapContentSize": "androidx.compose.foundation.layout.wrapContentSize",
    "wrapContentWidth": "androidx.compose.foundation.layout.wrapContentWidth",
    "wrapContentHeight": "androidx.compose.foundation.layout.wrapContentHeight",
    "rotate": "androidx.compose.ui.draw.rotate",
    "scale": "androidx.compose.ui.draw.scale",
    "zIndex": "androidx.compose.ui.zIndex",
    "testTag": "androidx.compose.ui.platform.testTag",
    "semantics": "androidx.compose.ui.semantics.semantics",
    "scaleIn": "androidx.compose.animation.scaleIn",
    "scaleOut": "androidx.compose.animation.scaleOut",
    "expandVertically": "androidx.compose.animation.expandVertically",
    "shrinkVertically": "androidx.compose.animation.shrinkVertically",
    "togetherWith": "androidx.compose.animation.togetherWith",
    "FastOutSlowInEasing": "androidx.compose.animation.core.FastOutSlowInEasing",
    "navArgument": "androidx.navigation.navArgument",
    "NavType": "androidx.navigation.NavType",
    "AndroidView": "androidx.compose.ui.viewinterop.AndroidView",
    "AndroidViewModel": "androidx.lifecycle.AndroidViewModel",
    "SavedStateHandle": "androidx.lifecycle.SavedStateHandle",
}

def load_state():
    default = {
        "opt_ins": [],
        "min_compile_sdk": 0,
        "min_sdk": 0,
        "enable_build_config": False,
        "desugaring": False,
        "excludes": [],
        "jvm_target": "",
        "disable_lint": False,
        "fix_bootclasspath": False,
        "force_compile_sdk": 0,
    }
    if os.path.isfile(STATE_PATH):
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            default.update(data)
        except Exception:
            pass
    return default

def save_state(state):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f)

def write_autoheal_init_gradle(state):
    os.makedirs(os.path.dirname(INIT_GRADLE_PATH), exist_ok=True)
    lines = ["// Auto-generated by ZipForge Auto-Heal Engine"]
    if state["opt_ins"] or state["jvm_target"] or state["fix_bootclasspath"]:
        lines.append("gradle.taskGraph.whenReady { graph ->")
        lines.append("    graph.allTasks.each { t ->")
        if state["opt_ins"]:
            opts_lit = ", ".join(f"'-opt-in={o}'" for o in sorted(set(state["opt_ins"])))
            lines.append("        if (t.class.name.contains('KotlinCompile')) {")
            lines.append(f"            def extraOpts = [{opts_lit}]")
            lines.append("            try { t.compilerOptions?.freeCompilerArgs?.addAll(extraOpts) } catch (ignored) {")
            lines.append("                try { t.kotlinOptions?.freeCompilerArgs = ((t.kotlinOptions?.freeCompilerArgs ?: []) + extraOpts).unique() } catch (ignored2) {}")
            lines.append("            }")
            lines.append("        }")
        if state["jvm_target"]:
            jt = state["jvm_target"]
            lines.append("        if (t instanceof org.gradle.api.tasks.compile.JavaCompile) {")
            lines.append(f"            try {{ t.sourceCompatibility = '{jt}'; t.targetCompatibility = '{jt}' }} catch (ignored) {{}}")
            lines.append("        } else if (t.class.name.contains('KotlinCompile')) {")
            lines.append("            try {")
            lines.append("                def enumCls = t.class.classLoader.loadClass('org.jetbrains.kotlin.gradle.dsl.JvmTarget')")
            lines.append(f"                t.compilerOptions?.jvmTarget?.set(enumCls.fromTarget('{jt}'))")
            lines.append(f"            }} catch (ignored) {{ try {{ t.kotlinOptions?.jvmTarget = '{jt}' }} catch (ignored2) {{}} }}")
            lines.append("        }")
        if state["fix_bootclasspath"]:
            pref_sdk = int(state["force_compile_sdk"]) if state["force_compile_sdk"] > 0 else 0
            lines.append("        if (t instanceof org.gradle.api.tasks.compile.JavaCompile) {")
            lines.append("            try { t.options?.release?.set((Integer) null) } catch (ignored) {}")
            lines.append("            try {")
            lines.append("                def args = t.options?.compilerArgs")
            lines.append("                if (args != null) {")
            lines.append("                    def cleaned = []")
            lines.append("                    def skipNext = false")
            lines.append("                    args.each { a ->")
            lines.append("                        if (skipNext) { skipNext = false }")
            lines.append("                        else if (a == '--release') { skipNext = true }")
            lines.append("                        else if (a != null && a.toString().startsWith('--release=')) { }")
            lines.append("                        else { cleaned << a }")
            lines.append("                    }")
            lines.append("                    t.options.compilerArgs = cleaned")
            lines.append("                }")
            lines.append("            } catch (ignored) {}")
            lines.append("            def jarFile = null")
            lines.append("            try {")
            lines.append("                def sdkHome = System.getenv('ANDROID_HOME') ?: System.getenv('ANDROID_SDK_ROOT') ?: '/usr/local/lib/android/sdk'")
            lines.append("                def pDir = new File(sdkHome, 'platforms')")
            if pref_sdk > 0:
                lines.append(f"                def prefJar = new File(pDir, 'android-{pref_sdk}/android.jar')")
                lines.append("                if (prefJar.isFile()) jarFile = prefJar")
            lines.append("                if (jarFile == null && pDir.isDirectory()) {")
            lines.append("                    def candidates = pDir.listFiles()?.collect { d ->")
            lines.append("                        def m = (d.name =~ /^android-(\\d+(?:\\.\\d+)?)$/)")
            lines.append("                        def j = new File(d, 'android.jar')")
            lines.append("                        (m.matches() && j.isFile()) ? [sdk: (m[0][1].toDouble()), jar: j] : null")
            lines.append("                    }?.findAll { it != null }?.sort { -it.sdk }")
            lines.append("                    if (candidates && !candidates.isEmpty()) {")
            lines.append("                        jarFile = candidates.find { it.sdk == 35.0d }?.jar ?: candidates.find { it.sdk == 34.0d }?.jar ?: candidates[0].jar")
            lines.append("                    }")
            lines.append("                }")
            lines.append("            } catch (ignored) {}")
            lines.append("            def healJarFc = (jarFile != null) ? t.project.files(jarFile) : null")
            lines.append("            def emptyBootFc = t.project.files()")
            lines.append("            t.doFirst { task ->")
            lines.append("                try { task.options?.release?.set((Integer) null) } catch (ignored) {}")
            lines.append("                try {")
            lines.append("                    def args = task.options?.compilerArgs")
            lines.append("                    if (args != null) {")
            lines.append("                        def cleaned = []")
            lines.append("                        def skipNext = false")
            lines.append("                        args.each { a ->")
            lines.append("                            if (skipNext) { skipNext = false }")
            lines.append("                            else if (a == '--release') { skipNext = true }")
            lines.append("                            else if (a != null && a.toString().startsWith('--release=')) { }")
            lines.append("                            else { cleaned << a }")
            lines.append("                        }")
            lines.append("                        task.options.compilerArgs = cleaned")
            lines.append("                    }")
            lines.append("                } catch (ignored) {}")
            lines.append("                try {")
            lines.append("                    def tgtVer = 8")
            lines.append("                    try {")
            lines.append("                        def tv = org.gradle.api.JavaVersion.toVersion(task.targetCompatibility ?: '1.8')")
            lines.append("                        tgtVer = Integer.parseInt(tv.majorVersion)")
            lines.append("                    } catch (ignored) {}")
            lines.append("                    if (tgtVer >= 9 && task.options?.bootstrapClasspath != null) {")
            lines.append("                        try { task.options.bootstrapClasspath = emptyBootFc } catch (ignored) {}")
            lines.append("                    }")
            lines.append("                    def hasAndroidInCp = false")
            lines.append("                    try {")
            lines.append("                        task.classpath?.files?.each { f -> if (f.name == 'android.jar') hasAndroidInCp = true }")
            lines.append("                    } catch (ignored) {}")
            lines.append("                    if (!hasAndroidInCp && healJarFc != null) {")
            lines.append("                        task.classpath = (task.classpath == null) ? healJarFc : (task.classpath + healJarFc)")
            lines.append("                    }")
            lines.append("                } catch (ignored) {}")
            lines.append("            }")
            lines.append("        }")
        lines.append("    }")
        lines.append("}")

    needs_android_hook = any([
        state["min_compile_sdk"] > 0,
        state["force_compile_sdk"] > 0,
        state["min_sdk"] > 0,
        state["enable_build_config"],
        state["desugaring"],
        len(state["excludes"]) > 0,
        state["disable_lint"],
    ])
    if needs_android_hook:
        lines.append("def applyHealAndroid = { ext ->")
        lines.append("    if (ext == null) return")
        if state["force_compile_sdk"] > 0:
            fsdk = int(state["force_compile_sdk"])
            lines.append(f"    try {{ ext.compileSdk = {fsdk} }} catch (ignored) {{")
            lines.append(f"        try {{ ext.compileSdkVersion({fsdk}) }} catch (ignored2) {{}}")
            lines.append("    }")
        elif state["min_compile_sdk"] > 0:
            sdk = int(state["min_compile_sdk"])
            lines.append(f"    try {{ def cur = ext.compileSdk ?: 0; if ((cur as int) < {sdk}) ext.compileSdk = {sdk} }} catch (ignored) {{")
            lines.append(f"        try {{ ext.compileSdkVersion({sdk}) }} catch (ignored2) {{}}")
            lines.append("    }")
        if state["min_sdk"] > 0:
            msdk = int(state["min_sdk"])
            lines.append(f"    try {{ def curM = ext.defaultConfig?.minSdk ?: 0; if ((curM as int) < {msdk}) ext.defaultConfig.minSdk = {msdk} }} catch (ignored) {{")
            lines.append(f"        try {{ ext.defaultConfig.minSdkVersion({msdk}) }} catch (ignored2) {{}}")
            lines.append("    }")
        if state["enable_build_config"]:
            lines.append("    try { ext.buildFeatures.buildConfig = true } catch (ignored) {}")
        if state["desugaring"]:
            lines.append("    try { ext.compileOptions.coreLibraryDesugaringEnabled = true } catch (ignored) {}")
        for ex in sorted(set(state["excludes"])):
            safe_ex = ex.replace("'", "")
            lines.append(f"    try {{ ext.packaging.resources.excludes.add('{safe_ex}') }} catch (ignored) {{")
            lines.append(f"        try {{ ext.packagingOptions.excludes.add('{safe_ex}') }} catch (ignored2) {{}}")
            lines.append("    }")
        lines.append("}")
        lines.append("allprojects { p ->")
        lines.append("    ['com.android.application', 'com.android.library'].each { pid ->")
        lines.append("        p.pluginManager.withPlugin(pid) {")
        lines.append("            def ac = p.extensions.findByName('androidComponents')")
        lines.append("            if (ac != null) {")
        lines.append("                try { ac.finalizeDsl { ext -> applyHealAndroid(ext) } } catch (ignored) {")
        lines.append("                    p.afterEvaluate { applyHealAndroid(p.extensions.findByName('android')) }")
        lines.append("                }")
        lines.append("            } else {")
        lines.append("                p.afterEvaluate { applyHealAndroid(p.extensions.findByName('android')) }")
        lines.append("            }")
        lines.append("        }")
        lines.append("    }")
        if state["desugaring"]:
            lines.append("    p.afterEvaluate {")
            lines.append("        if (p.configurations.findByName('coreLibraryDesugaring') != null) {")
            lines.append("            try { p.dependencies.add('coreLibraryDesugaring', 'com.android.tools:desugar_jdk_libs:2.1.4') } catch (ignored) {}")
            lines.append("        }")
            lines.append("    }")
        if state["disable_lint"]:
            lines.append("    p.tasks.configureEach { t ->")
            lines.append("        try { if (t.name != null && t.name.toLowerCase().contains('lint')) t.enabled = false } catch (ignored) {}")
            lines.append("    }")
        lines.append("}")

    with open(INIT_GRADLE_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

def resolve_local_kt_path(raw_path):
    p = raw_path.strip()
    if p.startswith("file://"):
        p = p[7:]
    if os.path.isfile(p):
        return p
    cwd = os.getcwd().replace("\\", "/").rstrip("/")
    norm = p.replace("\\", "/")
    if norm.startswith(cwd + "/"):
        rel = norm[len(cwd) + 1:]
        if os.path.isfile(rel):
            return rel
    parts = norm.split("/")
    for idx in range(len(parts)):
        cand = os.path.join(*parts[idx:])
        if os.path.isfile(cand):
            return cand
    return None

def insert_kotlin_import(kt_path, import_target):
    try:
        with open(kt_path, "r", encoding="utf-8") as f:
            txt = f.read()
    except Exception:
        return False
    imp_line = f"import {import_target}"
    pkg_prefix = import_target.rsplit(".", 1)[0] + ".*"
    existing_lines = [ln.strip() for ln in txt.splitlines()]
    if imp_line in existing_lines:
        return False
    if " as " not in import_target and f"import {pkg_prefix}" in existing_lines:
        return False

    lines = txt.splitlines(keepends=True)
    insert_idx = 0
    last_import_idx = -1
    pkg_idx = -1
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("package "):
            pkg_idx = idx
        elif s.startswith("import "):
            last_import_idx = idx
    if last_import_idx >= 0:
        insert_idx = last_import_idx + 1
        lines.insert(insert_idx, imp_line + "\n")
    elif pkg_idx >= 0:
        insert_idx = pkg_idx + 1
        lines.insert(insert_idx, "\n" + imp_line + "\n")
    else:
        lines.insert(0, imp_line + "\n\n")

    with open(kt_path, "w", encoding="utf-8") as f:
        f.write("".join(lines))
    return True

def find_nearest_module_dir(file_path):
    cur = os.path.dirname(os.path.abspath(file_path))
    root = os.path.abspath(".")
    while cur.startswith(root):
        if os.path.isfile(os.path.join(cur, "build.gradle.kts")) or os.path.isfile(os.path.join(cur, "build.gradle")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return root

def read_module_namespace(mod_dir):
    for name in ("build.gradle.kts", "build.gradle"):
        gp = os.path.join(mod_dir, name)
        if os.path.isfile(gp):
            try:
                with open(gp, "r", encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
                m = re.search(r'\bnamespace\s*=?\s*["\']([A-Za-z0-9_.]+)["\']', txt)
                if m:
                    return m.group(1)
            except Exception:
                pass
    mf = os.path.join(mod_dir, "src", "main", "AndroidManifest.xml")
    if os.path.isfile(mf):
        try:
            with open(mf, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            m = re.search(r'\bpackage\s*=\s*["\']([A-Za-z0-9_.]+)["\']', txt)
            if m:
                return m.group(1)
        except Exception:
            pass
    return None

def ensure_material_icons_extended(mod_dir):
    has_bom = False
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules"}]
        for fn in files:
            if fn in ("build.gradle.kts", "build.gradle", "libs.versions.toml"):
                try:
                    with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                        if "compose-bom" in f.read():
                            has_bom = True
                            break
                except Exception:
                    pass
    dep_coord = "androidx.compose.material:material-icons-extended" if has_bom else "androidx.compose.material:material-icons-extended:1.7.8"
    for name in ("build.gradle.kts", "build.gradle"):
        gp = os.path.join(mod_dir, name)
        if not os.path.isfile(gp):
            continue
        try:
            with open(gp, "r", encoding="utf-8") as f:
                txt = f.read()
            if "material-icons-extended" in txt or "material.icons.extended" in txt:
                return False
            dep_line = f'    implementation("{dep_coord}")\n' if name.endswith(".kts") else f"    implementation '{dep_coord}'\n"
            m = re.search(r'^\s*dependencies\s*\{', txt, re.MULTILINE)
            if m:
                idx = m.end()
                txt = txt[:idx] + "\n" + dep_line + txt[idx:]
            else:
                txt += "\ndependencies {\n" + dep_line + "}\n"
            with open(gp, "w", encoding="utf-8") as f:
                f.write(txt)
            return True
        except Exception:
            pass
    return False

def heal_single_line_at_line(kt_path, line_no):
    # 1. Try AST/segment-based fixer first (handles Text & BasicText)
    try:
        from apply_android_branding import fix_text_single_line_in_kt
        with open(kt_path, "r", encoding="utf-8") as f:
            orig = f.read()
        fixed_src = fix_text_single_line_in_kt(orig)
        if fixed_src != orig:
            with open(kt_path, "w", encoding="utf-8") as f:
                f.write(fixed_src)
            print(f"Auto-Heal: Fixed Text/BasicText(singleLine=...) in {kt_path}")
            return True
    except Exception:
        pass

    # 2. Surgical compiler-line fallback for any other composable/call rejecting singleLine
    try:
        with open(kt_path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines(keepends=True)
        idx = line_no - 1
        if not (0 <= idx < len(lines)):
            return False
        target_line = lines[idx]
        if "singleLine" not in target_line:
            return False
        ctx_window = "".join(lines[max(0, idx - 8):idx + 1])
        is_text_call = bool(re.search(r"\b(?:Basic)?Text\s*\(", ctx_window)) and not bool(re.search(r"\b(?:Outlined|Basic|Secure)?TextField\s*\(", ctx_window))
        updated = target_line
        if is_text_call and "maxLines" not in ctx_window:
            updated = re.sub(r"\bsingleLine\s*=\s*true\b", "maxLines = 1", updated)
        if updated == target_line:
            updated = re.sub(r",\s*\bsingleLine\s*=\s*[^,)\r\n]+", "", updated)
            updated = re.sub(r"\bsingleLine\s*=\s*[^,)\r\n]+\s*,\s*", "", updated)
            updated = re.sub(r"\bsingleLine\s*=\s*[^,)\r\n]+", "", updated)
            updated = re.sub(r"\.singleLine\s*(?:\([^)]*\))?", "", updated)
            updated = re.sub(r"\(\s*,", "(", updated)
            updated = re.sub(r",\s*\)", ")", updated)
        if updated != target_line:
            lines[idx] = updated
            with open(kt_path, "w", encoding="utf-8") as f:
                f.write("".join(lines))
            print(f"Auto-Heal: Surgically fixed singleLine at {kt_path}:{line_no}")
            return True
    except Exception:
        pass
    return False

def fix_invalid_escapes(lines, flagged_lines):
    # Scanner over the whole file (code / string / char / raw-string /
    # comment states). On compiler-flagged lines only, an invalid
    # escape inside a regular string or char literal gets its
    # backslash doubled ("\d" -> "\\d") — exactly what the Kotlin
    # compiler demands. Returns the new line list, or None.
    import bisect
    text = "".join(lines)
    starts = []
    off = 0
    for ln in lines:
        starts.append(off)
        off += len(ln)

    def line_of(pos):
        return bisect.bisect_right(starts, pos)

    VALID = set("tbnr'\"\\u") | {chr(36)}
    TQ = '"' * 3
    inserts = set()
    i = 0
    n = len(text)
    state = "code"
    depth = 0
    while i < n:
        c = text[i]
        if state == "code":
            if text.startswith(TQ, i):
                state = "raw"
                i += 3
                continue
            if c == '"':
                state = "string"
                i += 1
                continue
            if c == "'":
                state = "char"
                i += 1
                continue
            if text.startswith("//", i):
                state = "line_comment"
                i += 2
                continue
            if text.startswith("/*", i):
                state = "block_comment"
                depth = 1
                i += 2
                continue
            i += 1
            continue
        if state == "raw":
            if text.startswith(TQ, i):
                state = "code"
                i += 3
                continue
            i += 1
            continue
        if state == "line_comment":
            if c == "\n":
                state = "code"
            i += 1
            continue
        if state == "block_comment":
            if text.startswith("/*", i):
                depth += 1
                i += 2
                continue
            if text.startswith("*/", i):
                depth -= 1
                i += 2
                if depth <= 0:
                    state = "code"
                continue
            i += 1
            continue
        quote = '"' if state == "string" else "'"
        if c == "\\":
            nxt = text[i + 1] if i + 1 < n else ""
            if nxt and nxt not in VALID:
                if line_of(i) in flagged_lines:
                    inserts.add(i)
                i += 2
                continue
            i += 2
            continue
        if c == quote or c == "\n":
            state = "code"
            i += 1
            continue
        i += 1
        continue
    if not inserts:
        return None
    out = []
    prev = 0
    for pos in sorted(inserts):
        out.append(text[prev:pos])
        out.append("\\")
        prev = pos
    out.append(text[prev:])
    return "".join(out).splitlines(keepends=True)


def flip_val_to_var(kt_path, line_no):
    # The compiler flagged an assignment to a 'val'. Find the assigned
    # name on that line, then flip its own declaration in this file
    # from val to var. Function parameters are never touched (they
    # sit inside an unclosed '(' at the declaration point), and
    # another object's property is never touched either.
    try:
        with open(kt_path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines(keepends=True)
    except Exception:
        return False
    idx = line_no - 1
    if not (0 <= idx < len(lines)):
        return False
    assign_line = lines[idx]
    m = re.search(
        r"(?:this\s*\.\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*"
        r"(?:\+\+|--|[+\-*/%]?=[^=])",
        assign_line,
    )
    if not m:
        return False
    name = m.group(1)
    if name in ("val", "var", "if", "for", "while", "return",
                "this", "super", "when", "else"):
        return False
    start = m.start(1)
    if start > 0 and assign_line[start - 1] == ".":
        if not assign_line[:start - 1].rstrip().endswith("this"):
            return False
    decl_pat = re.compile(
        r"^\s*(?:private\s+|protected\s+|internal\s+|public\s+|"
        r"lateinit\s+|override\s+|final\s+)*val\s+" + re.escape(name) + r"\b"
    )
    for j, ln in enumerate(lines):
        if not decl_pat.match(ln):
            continue
        kw = re.search(r"\bval\b", ln)
        if not kw:
            continue
        prefix = "".join(lines[:j]) + ln[:kw.start()]
        if prefix.count("(") > prefix.count(")"):
            continue
        lines[j] = ln[:kw.start()] + "var" + ln[kw.end():]
        try:
            with open(kt_path, "w", encoding="utf-8") as f:
                f.write("".join(lines))
            print(f"Auto-Heal: Changed 'val {name}' to 'var {name}' in {kt_path}")
            return True
        except Exception:
            return False
    return False


def heal_kotlin_source_errors(log_text):
    # Deterministic fixes for two mistakes AI-generated Kotlin makes
    # constantly — no AI and no quota needed:
    #   * "Unsupported escape sequence" (e.g. "\d" in a plain string)
    #   * "'val' cannot be reassigned"
    fixed_any = False
    esc_pat = re.compile(
        r"(?:e:\s*)?(?:file://)?([^\s:]+\.kt):(\d+):(\d+)\s+"
        r"Unsupported escape sequence"
    )
    flagged_by_file = {}
    for m in esc_pat.finditer(log_text):
        flagged_by_file.setdefault(m.group(1), set()).add(int(m.group(2)))
    for raw_file, flagged_lines in flagged_by_file.items():
        kt_path = resolve_local_kt_path(raw_file)
        if not kt_path:
            continue
        try:
            with open(kt_path, "r", encoding="utf-8") as f:
                lines = f.read().splitlines(keepends=True)
        except Exception:
            continue
        new_lines = fix_invalid_escapes(lines, flagged_lines)
        if new_lines is not None:
            try:
                with open(kt_path, "w", encoding="utf-8") as f:
                    f.write("".join(new_lines))
                print(
                    "Auto-Heal: Fixed invalid string escapes in "
                    f"{kt_path} (lines {sorted(flagged_lines)})"
                )
                fixed_any = True
            except Exception:
                pass

    val_pat = re.compile(
        r"(?:e:\s*)?(?:file://)?([^\s:]+\.kt):(\d+):(\d+)\s+"
        r"'val' cannot be reassigned"
    )
    seen_val = set()
    for m in val_pat.finditer(log_text):
        raw_file, line_no = m.group(1), int(m.group(2))
        if (raw_file, line_no) in seen_val:
            continue
        seen_val.add((raw_file, line_no))
        kt_path = resolve_local_kt_path(raw_file)
        if not kt_path:
            continue
        if flip_val_to_var(kt_path, line_no):
            fixed_any = True
    return fixed_any


def heal_unresolved_kotlin_symbols(log_text):
    fixed_any = False
    patterns = [
        re.compile(r"(?:e:\s*)?(?:file://)?([^\s:]+\.kt):(\d+)(?::\d+)?\s+Unresolved reference\s+'([^']+)'"),
        re.compile(r"(?:e:\s*)?([^\s:]+\.kt):\s*\((\d+),\s*\d+\):\s*Unresolved reference:\s*([A-Za-z0-9_]+)"),
        re.compile(r"(?:e:\s*)?(?:file://)?([^\s:]+\.kt):(\d+)(?::\d+)?\s+No parameter with name\s+'([^']+)'"),
        re.compile(r"(?:e:\s*)?([^\s:]+\.kt):\s*\((\d+),\s*\d+\):\s*Cannot find a parameter with this name:\s*([A-Za-z0-9_]+)"),
    ]
    matches = []
    for pat in patterns:
        for m in pat.finditer(log_text):
            matches.append((m.group(1), int(m.group(2)), m.group(3)))

    seen = set()
    for raw_file, line_no, sym in matches:
        key = (raw_file, line_no if sym == "singleLine" else 0, sym)
        if key in seen:
            continue
        seen.add(key)
        kt_path = resolve_local_kt_path(raw_file)
        if not kt_path:
            continue
        try:
            with open(kt_path, "r", encoding="utf-8") as f:
                kt_lines = f.read().splitlines()
            src_line = "\n".join(kt_lines[max(0, line_no - 2):min(len(kt_lines), line_no + 1)])
        except Exception:
            src_line = ""

        # Handle Icons.<Style>.<Name>
        icon_hit = re.search(r"\bIcons\.(AutoMirrored\.(?:Filled|Outlined|Rounded)|Default|Filled|Rounded|Outlined|Sharp|TwoTone)\." + re.escape(sym) + r"\b", src_line)
        if icon_hit:
            style = icon_hit.group(1)
            pkg_map = {
                "Default": "androidx.compose.material.icons.filled.*",
                "Filled": "androidx.compose.material.icons.filled.*",
                "Rounded": "androidx.compose.material.icons.rounded.*",
                "Outlined": "androidx.compose.material.icons.outlined.*",
                "Sharp": "androidx.compose.material.icons.sharp.*",
                "TwoTone": "androidx.compose.material.icons.twotone.*",
                "AutoMirrored.Filled": "androidx.compose.material.icons.automirrored.filled.*",
                "AutoMirrored.Outlined": "androidx.compose.material.icons.automirrored.outlined.*",
                "AutoMirrored.Rounded": "androidx.compose.material.icons.automirrored.rounded.*",
            }
            if insert_kotlin_import(kt_path, "androidx.compose.material.icons.Icons"):
                fixed_any = True
            if style in pkg_map and insert_kotlin_import(kt_path, pkg_map[style]):
                fixed_any = True
            if ensure_material_icons_extended(find_nearest_module_dir(kt_path)):
                print(f"Auto-Heal: Added material-icons-extended for Icons.{style}.{sym}")
                fixed_any = True
            continue

        if sym == "R":
            ns = read_module_namespace(find_nearest_module_dir(kt_path))
            if ns and insert_kotlin_import(kt_path, f"{ns}.R"):
                print(f"Auto-Heal: Added import {ns}.R to {kt_path}")
                fixed_any = True
            continue

        if sym == "singleLine":
            if heal_single_line_at_line(kt_path, line_no):
                fixed_any = True
            continue

        if sym in SYMBOL_IMPORTS:
            if insert_kotlin_import(kt_path, SYMBOL_IMPORTS[sym]):
                print(f"Auto-Heal: Added missing import {SYMBOL_IMPORTS[sym]} to {kt_path}")
                fixed_any = True

    return fixed_any

def heal_manifests(log_text):
    fixed_any = False
    manifests = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules"}]
        if "AndroidManifest.xml" in files and "src" in root.replace("\\", "/"):
            manifests.append(os.path.join(root, "AndroidManifest.xml"))

    if "android:exported needs to be explicitly specified" in log_text or "FLAG_MUTABLE" in log_text:
        for mf in manifests:
            try:
                tree = ET.parse(mf)
                root = tree.getroot()
                changed = False
                for tag in ("activity", "activity-alias", "service", "receiver"):
                    for elem in root.findall(f".//{tag}"):
                        if elem.find("intent-filter") is not None and f"{{{ANDROID_NS}}}exported" not in elem.attrib:
                            txt = ET.tostring(elem, encoding="unicode")
                            is_launcher = "android.intent.action.MAIN" in txt and "android.intent.category.LAUNCHER" in txt
                            elem.attrib[f"{{{ANDROID_NS}}}exported"] = "true" if is_launcher else "false"
                            changed = True
                if changed:
                    tree.write(mf, encoding="utf-8", xml_declaration=True)
                    print(f"Auto-Heal: Added missing android:exported in {mf}")
                    fixed_any = True
            except Exception:
                pass

    attr_hits = re.findall(r"Manifest merger failed\s*:\s*Attribute application@([A-Za-z0-9_]+)\s+value=", log_text)
    if attr_hits:
        for mf in manifests:
            try:
                tree = ET.parse(mf)
                root = tree.getroot()
                app_el = root.find("application")
                if app_el is None:
                    continue
                cur = [x.strip() for x in app_el.attrib.get(f"{{{TOOLS_NS}}}replace", "").split(",") if x.strip()]
                changed = False
                for attr in attr_hits:
                    fq = f"android:{attr}"
                    if fq not in cur:
                        cur.append(fq)
                        changed = True
                if changed:
                    app_el.attrib[f"{{{TOOLS_NS}}}replace"] = ",".join(cur)
                    tree.write(mf, encoding="utf-8", xml_declaration=True)
                    print(f"Auto-Heal: Added tools:replace={','.join(cur)} in {mf}")
                    fixed_any = True
            except Exception:
                pass
    return fixed_any

def heal_missing_namespaces(log_text):
    if "Namespace not specified" not in log_text:
        return False
    fixed_any = False
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules"}]
        for fn in files:
            if fn not in ("build.gradle", "build.gradle.kts"):
                continue
            gp = os.path.join(root, fn)
            try:
                with open(gp, "r", encoding="utf-8") as f:
                    txt = f.read()
                if "android {" not in txt and "android{" not in txt:
                    continue
                if re.search(r"\bnamespace\b", txt):
                    continue
                ns = read_module_namespace(root) or ("com.zipforge." + re.sub(r"[^a-z0-9]", "", os.path.basename(os.path.abspath(root)).lower() or "lib"))
                ns_line = f'    namespace = "{ns}"\n' if fn.endswith(".kts") else f"    namespace '{ns}'\n"
                new_txt = re.sub(r"(android\s*\{)", r"\1\n" + ns_line, txt, count=1)
                if new_txt != txt:
                    with open(gp, "w", encoding="utf-8") as f:
                        f.write(new_txt)
                    print(f"Auto-Heal: Added namespace '{ns}' in {gp}")
                    fixed_any = True
            except Exception:
                pass
    return fixed_any

def heal_r8_missing_classes(log_text):
    missing = re.findall(r"Missing class ([A-Za-z0-9_.$]+)", log_text)
    if not missing:
        return False
    pro_files = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules"}]
        if "proguard-rules.pro" in files:
            pro_files.append(os.path.join(root, "proguard-rules.pro"))
    if not pro_files:
        return False
    fixed_any = False
    rules = []
    seen = set()
    for cls in missing:
        pkg = cls.rsplit(".", 1)[0] if "." in cls else cls
        rule = f"-dontwarn {pkg}.**"
        if rule not in seen:
            seen.add(rule)
            rules.append(rule)
    for pf in pro_files:
        try:
            with open(pf, "r", encoding="utf-8") as f:
                txt = f.read()
            to_add = [r for r in rules if r not in txt]
            if to_add:
                with open(pf, "a", encoding="utf-8") as f:
                    f.write("\n# Auto-added by ZipForge Auto-Heal\n" + "\n".join(to_add) + "\n")
                print(f"Auto-Heal: Added {len(to_add)} R8 -dontwarn rules to {pf}")
                fixed_any = True
        except Exception:
            pass
    return fixed_any

def heal_gradle_and_state(log_text):
    state = load_state()
    changed = False

    # 1. Missing OptIn experimental annotations
    if any(k in log_text for k in ("requires opt-in", "is experimental", "ExperimentalMaterial3Api", "ExperimentalFoundationApi", "ExperimentalLayoutApi")):
        for fqn in re.findall(r"\b((?:androidx\.compose|kotlinx\.coroutines)\.[A-Za-z0-9_.]*Experimental[A-Za-z0-9_]*)\b", log_text):
            if fqn not in state["opt_ins"]:
                state["opt_ins"].append(fqn)
                print(f"Auto-Heal: Added -opt-in={fqn}")
                changed = True

    # 2. compileSdk too low
    for m in re.finditer(r"compile against version (\d+) or later", log_text):
        req_sdk = int(m.group(1))
        if req_sdk > state["min_compile_sdk"]:
            state["min_compile_sdk"] = req_sdk
            print(f"Auto-Heal: Bumped compileSdk to {req_sdk}")
            changed = True

    # 3. minSdk too low
    for m in re.finditer(r"minSdkVersion \d+ cannot be smaller than version (\d+)", log_text):
        req_min = int(m.group(1))
        if req_min > state["min_sdk"]:
            state["min_sdk"] = req_min
            print(f"Auto-Heal: Bumped minSdk to {req_min}")
            changed = True

    # 4. BuildConfig disabled
    if re.search(r"Unresolved reference\s+'?BuildConfig'?", log_text) and not state["enable_build_config"]:
        state["enable_build_config"] = True
        print("Auto-Heal: Enabled buildFeatures.buildConfig = true")
        changed = True

    # 5. Core library desugaring
    if "isCoreLibraryDesugaringEnabled" in log_text and not state["desugaring"]:
        state["desugaring"] = True
        print("Auto-Heal: Enabled coreLibraryDesugaring")
        changed = True

    # 6. Duplicate META-INF packaging excludes
    for m in re.finditer(r"(?:OS independent path|files found with path)\s+'([^']+)'", log_text):
        path = m.group(1).strip()
        if path and path not in state["excludes"]:
            state["excludes"].append(path)
            print(f"Auto-Heal: Excluded duplicate resource '{path}'")
            changed = True

    # 7. JVM target mismatch
    if "Inconsistent JVM-target compatibility" in log_text or "Cannot inline bytecode built with JVM target" in log_text:
        target = None
        pair = re.search(r"Inconsistent JVM-target compatibility detected for tasks '[^']+' \((\d+(?:\.\d+)?)\) and '[^']+' \((\d+(?:\.\d+)?)\)", log_text)
        if pair:
            def _jvm_num(s):
                return 8.0 if s == "1.8" else float(s)
            target = pair.group(1) if _jvm_num(pair.group(1)) >= _jvm_num(pair.group(2)) else pair.group(2)
        if target is None:
            m = re.search(r"built with JVM target (\d+(?:\.\d+)?)", log_text)
            target = m.group(1) if m else "17"
        if state["jvm_target"] != target:
            state["jvm_target"] = target
            print(f"Auto-Heal: Aligned Java & Kotlin jvmTarget to {target}")
            changed = True

    # 8. Lint errors
    if ("Lint found" in log_text or "lintVital" in log_text) and not state["disable_lint"]:
        state["disable_lint"] = True
        print("Auto-Heal: Disabled failing lint task")
        changed = True

    if changed:
        save_state(state)
        write_autoheal_init_gradle(state)
        if state["min_compile_sdk"] >= 34 and os.path.isfile(GRADLE_PROPS_PATH):
            try:
                with open(GRADLE_PROPS_PATH, "r", encoding="utf-8", errors="ignore") as f:
                    gp_txt = f.read()
                if "android.suppressUnsupportedCompileSdk" not in gp_txt:
                    with open(GRADLE_PROPS_PATH, "a", encoding="utf-8") as f:
                        f.write("\nandroid.suppressUnsupportedCompileSdk=34,35,36\n")
            except Exception:
                pass
    return changed

JAVA_SYMBOL_IMPORTS = {
    "Activity": "android.app.Activity",
    "Bundle": "android.os.Bundle",
    "Handler": "android.os.Handler",
    "Looper": "android.os.Looper",
    "Build": "android.os.Build",
    "VibrationEffect": "android.os.VibrationEffect",
    "Vibrator": "android.os.Vibrator",
    "SystemClock": "android.os.SystemClock",
    "Environment": "android.os.Environment",
    "Context": "android.content.Context",
    "Intent": "android.content.Intent",
    "SharedPreferences": "android.content.SharedPreferences",
    "DialogInterface": "android.content.DialogInterface",
    "PackageManager": "android.content.pm.PackageManager",
    "Uri": "android.net.Uri",
    "Color": "android.graphics.Color",
    "Paint": "android.graphics.Paint",
    "Canvas": "android.graphics.Canvas",
    "Typeface": "android.graphics.Typeface",
    "Bitmap": "android.graphics.Bitmap",
    "BitmapFactory": "android.graphics.BitmapFactory",
    "GradientDrawable": "android.graphics.drawable.GradientDrawable",
    "View": "android.view.View",
    "ViewGroup": "android.view.ViewGroup",
    "Gravity": "android.view.Gravity",
    "LayoutInflater": "android.view.LayoutInflater",
    "Window": "android.view.Window",
    "WindowManager": "android.view.WindowManager",
    "MotionEvent": "android.view.MotionEvent",
    "KeyEvent": "android.view.KeyEvent",
    "DisplayMetrics": "android.util.DisplayMetrics",
    "Log": "android.util.Log",
    "TypedValue": "android.util.TypedValue",
    "Toast": "android.widget.Toast",
    "TextView": "android.widget.TextView",
    "Button": "android.widget.Button",
    "ImageButton": "android.widget.ImageButton",
    "EditText": "android.widget.EditText",
    "ImageView": "android.widget.ImageView",
    "LinearLayout": "android.widget.LinearLayout",
    "FrameLayout": "android.widget.FrameLayout",
    "RelativeLayout": "android.widget.RelativeLayout",
    "ScrollView": "android.widget.ScrollView",
    "HorizontalScrollView": "android.widget.HorizontalScrollView",
    "CheckBox": "android.widget.CheckBox",
    "Switch": "android.widget.Switch",
    "SeekBar": "android.widget.SeekBar",
    "ProgressBar": "android.widget.ProgressBar",
    "Spinner": "android.widget.Spinner",
    "ArrayAdapter": "android.widget.ArrayAdapter",
    "ListView": "android.widget.ListView",
    "GridLayout": "android.widget.GridLayout",
    "AlertDialog": "android.app.AlertDialog",
    "NotificationManager": "android.app.NotificationManager",
    "NotificationChannel": "android.app.NotificationChannel",
    "PendingIntent": "android.app.PendingIntent",
    "Manifest": "android.Manifest",
    "WebView": "android.webkit.WebView",
    "WebSettings": "android.webkit.WebSettings",
    "WebViewClient": "android.webkit.WebViewClient",
    "AppCompatActivity": "androidx.appcompat.app.AppCompatActivity",
    "Fragment": "androidx.fragment.app.Fragment",
    "FragmentActivity": "androidx.fragment.app.FragmentActivity",
    "ContextCompat": "androidx.core.content.ContextCompat",
    "ActivityCompat": "androidx.core.app.ActivityCompat",
    "NotificationCompat": "androidx.core.app.NotificationCompat",
    "WindowCompat": "androidx.core.view.WindowCompat",
    "RecyclerView": "androidx.recyclerview.widget.RecyclerView",
    "LinearLayoutManager": "androidx.recyclerview.widget.LinearLayoutManager",
    "CardView": "androidx.cardview.widget.CardView",
    "ConstraintLayout": "androidx.constraintlayout.widget.ConstraintLayout",
    "List": "java.util.List",
    "ArrayList": "java.util.ArrayList",
    "Map": "java.util.Map",
    "HashMap": "java.util.HashMap",
    "Set": "java.util.Set",
    "HashSet": "java.util.HashSet",
    "Collections": "java.util.Collections",
    "Arrays": "java.util.Arrays",
    "UUID": "java.util.UUID",
    "Date": "java.util.Date",
    "Calendar": "java.util.Calendar",
    "Locale": "java.util.Locale",
    "SimpleDateFormat": "java.text.SimpleDateFormat",
    "JSONObject": "org.json.JSONObject",
    "JSONArray": "org.json.JSONArray",
    "File": "java.io.File",
    "IOException": "java.io.IOException",
    "InputStream": "java.io.InputStream",
    "OutputStream": "java.io.OutputStream",
    "BufferedReader": "java.io.BufferedReader",
    "InputStreamReader": "java.io.InputStreamReader",
    "ColorStateList": "android.content.res.ColorStateList",
    "Resources": "android.content.res.Resources",
    "AssetManager": "android.content.res.AssetManager",
    "Drawable": "android.graphics.drawable.Drawable",
    "PreferenceManager": "android.preference.PreferenceManager",
    "InputMethodManager": "android.view.inputmethod.InputMethodManager",
    "ClipboardManager": "android.content.ClipboardManager",
    "ClipData": "android.content.ClipData",
    "ConnectivityManager": "android.net.ConnectivityManager",
    "TextUtils": "android.text.TextUtils",
    "Html": "android.text.Html",
    "SpannableString": "android.text.SpannableString",
    "MediaPlayer": "android.media.MediaPlayer",
    "ObjectAnimator": "android.animation.ObjectAnimator",
    "ValueAnimator": "android.animation.ValueAnimator",
    "Executors": "java.util.concurrent.Executors",
    "ExecutorService": "java.util.concurrent.ExecutorService",
    "Pattern": "java.util.regex.Pattern",
    "Matcher": "java.util.regex.Matcher",
    "Toolbar": "androidx.appcompat.widget.Toolbar",
    "FloatingActionButton": "com.google.android.material.floatingactionbutton.FloatingActionButton",
    "Snackbar": "com.google.android.material.snackbar.Snackbar",
    "FileProvider": "androidx.core.content.FileProvider",
}

def find_best_installed_platform_sdk():
    sdk_home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or "/usr/local/lib/android/sdk"
    p_dir = os.path.join(sdk_home, "platforms")
    if not os.path.isdir(p_dir):
        return 0
    installed = []
    for name in os.listdir(p_dir):
        m = re.match(r"^android-(\d+)(?:\.\d+)?$", name)
        if m and os.path.isfile(os.path.join(p_dir, name, "android.jar")):
            installed.append(int(m.group(1)))
    if not installed:
        return 0
    if 35 in installed:
        return 35
    if 34 in installed:
        return 34
    return max(installed)

def heal_missing_android_sdk(log_text):
    triggers = (
        re.search(r"error:\s*package\s+android\.(?:os|app|view|graphics|content|widget|util|net|webkit)\b.*\bdoes not exist", log_text)
        or "option --boot-class-path not allowed" in log_text
        or "Failed to find Platform SDK" in log_text
        or "failed to find target with hash string" in log_text
        or "compileSdkVersion is not specified" in log_text
        or "compileSdk is not specified" in log_text
    )
    if not triggers:
        return False

    changed_files = False
    chosen_sdk = find_best_installed_platform_sdk()

    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules"}]
        for fn in files:
            if fn not in ("build.gradle", "build.gradle.kts"):
                continue
            gp = os.path.join(root, fn)
            try:
                with open(gp, "r", encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
                new_lines = []
                file_modified = False
                for ln in txt.splitlines(keepends=True):
                    if re.search(r"\boptions\.release\b|\brelease\.set\s*\(|\brelease\s*=\s*\d+|['\"]--release['\"]", ln) and not ln.lstrip().startswith("//"):
                        new_lines.append("// [ZipForge Auto-Heal removed incompatible release flag] " + ln)
                        file_modified = True
                    else:
                        new_lines.append(ln)
                new_txt = "".join(new_lines)
                if chosen_sdk > 0 and ("android {" in new_txt or "android{" in new_txt) and not re.search(r"\bcompileSdk(?:Version)?\b", new_txt):
                    cs_line = f"    compileSdk = {chosen_sdk}\n" if fn.endswith(".kts") else f"    compileSdk {chosen_sdk}\n"
                    new_txt = re.sub(r"(android\s*\{)", r"\1\n" + cs_line, new_txt, count=1)
                    file_modified = True
                if file_modified:
                    with open(gp, "w", encoding="utf-8") as f:
                        f.write(new_txt)
                    print(f"Auto-Heal: Repaired Android SDK / javac release config in {gp}")
                    changed_files = True
            except Exception:
                pass

    state = load_state()
    state_changed = False
    if not state["fix_bootclasspath"]:
        state["fix_bootclasspath"] = True
        state_changed = True
    if chosen_sdk > 0 and state["force_compile_sdk"] != chosen_sdk:
        state["force_compile_sdk"] = chosen_sdk
        if chosen_sdk > state["min_compile_sdk"]:
            state["min_compile_sdk"] = chosen_sdk
        state_changed = True

    if state_changed:
        save_state(state)
        write_autoheal_init_gradle(state)
        print(f"Auto-Heal: Enabled android.jar bootClasspath fallback (SDK {chosen_sdk or 'auto'})")
        if os.path.isfile(GRADLE_PROPS_PATH):
            try:
                with open(GRADLE_PROPS_PATH, "r", encoding="utf-8", errors="ignore") as f:
                    gp_txt = f.read()
                if "android.suppressUnsupportedCompileSdk" not in gp_txt:
                    with open(GRADLE_PROPS_PATH, "a", encoding="utf-8") as f:
                        f.write("\nandroid.suppressUnsupportedCompileSdk=34,35,36\n")
            except Exception:
                pass

    return changed_files or state_changed

def insert_java_import(java_path, import_target):
    try:
        with open(java_path, "r", encoding="utf-8") as f:
            txt = f.read()
    except Exception:
        return False
    imp_line = f"import {import_target};"
    pkg_prefix = import_target.rsplit(".", 1)[0] + ".*"
    existing_lines = [ln.strip() for ln in txt.splitlines()]
    if imp_line in existing_lines or f"import {pkg_prefix};" in existing_lines:
        return False

    lines = txt.splitlines(keepends=True)
    last_import_idx = -1
    pkg_idx = -1
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("package "):
            pkg_idx = idx
        elif s.startswith("import "):
            last_import_idx = idx
    if last_import_idx >= 0:
        lines.insert(last_import_idx + 1, imp_line + "\n")
    elif pkg_idx >= 0:
        lines.insert(pkg_idx + 1, "\n" + imp_line + "\n")
    else:
        lines.insert(0, imp_line + "\n\n")

    with open(java_path, "w", encoding="utf-8") as f:
        f.write("".join(lines))
    return True

def heal_unresolved_java_symbols(log_text):
    fixed_any = False
    lines = log_text.splitlines()
    candidates = []
    for i, ln in enumerate(lines):
        m_pkg = re.match(r"^(?:error:\s*)?(.+?\.java):(\d+):\s*error:\s*package\s+([A-Z][A-Za-z0-9_]*)\s+does not exist", ln.strip())
        if m_pkg:
            candidates.append((m_pkg.group(1), m_pkg.group(3)))
            continue
        m_sym = re.match(r"^(?:error:\s*)?(.+?\.java):(\d+):\s*error:\s*cannot find symbol", ln.strip())
        if m_sym:
            raw_file = m_sym.group(1)
            for j in range(i + 1, min(len(lines), i + 7)):
                m_det = re.match(r"^\s*symbol:\s*(?:class|interface|variable)\s+([A-Za-z0-9_]+)", lines[j])
                if m_det:
                    candidates.append((raw_file, m_det.group(1)))
                    break

    seen = set()
    for raw_file, sym in candidates:
        key = (raw_file, sym)
        if key in seen:
            continue
        seen.add(key)
        java_path = resolve_local_kt_path(raw_file)
        if not java_path:
            continue
        if sym == "R":
            ns = read_module_namespace(find_nearest_module_dir(java_path))
            if ns and insert_java_import(java_path, f"{ns}.R"):
                print(f"Auto-Heal: Added Java import {ns}.R; to {java_path}")
                fixed_any = True
            continue
        if sym in JAVA_SYMBOL_IMPORTS:
            if insert_java_import(java_path, JAVA_SYMBOL_IMPORTS[sym]):
                print(f"Auto-Heal: Added Java import {JAVA_SYMBOL_IMPORTS[sym]}; to {java_path}")
                fixed_any = True
    return fixed_any

def _jvm_version_const(target):
    t = str(target).strip()
    if t in ("1.8", "8"):
        return "VERSION_1_8"
    if t in ("1.7", "7"):
        return "VERSION_1_7"
    return "VERSION_" + t.split(".")[0]

def heal_jvm_target_in_build_files(log_text):
    # Belt-and-braces companion to the init-script alignment: write the JVM
    # target directly into each module build file. This survives any Gradle
    # version and any init-script behaviour, because the fix lives in the
    # project itself. (A wrong wrapper Gradle once bypassed every init
    # script; a file patch cannot be bypassed.)
    if "Inconsistent JVM-target compatibility" not in log_text:
        return False
    target = "17"
    pair = re.search(r"Inconsistent JVM-target compatibility detected for tasks '[^']+' \((\d+(?:\.\d+)?)\) and '[^']+' \((\d+(?:\.\d+)?)\)", log_text)
    if pair:
        def _n(s):
            return 8.0 if s == "1.8" else float(s)
        target = pair.group(1) if _n(pair.group(1)) >= _n(pair.group(2)) else pair.group(2)
    const = _jvm_version_const(target)
    fixed_any = False
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge"}]
        for fn in files:
            if fn not in ("build.gradle", "build.gradle.kts"):
                continue
            gp = os.path.join(root, fn)
            try:
                with open(gp, "r", encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
            except Exception:
                continue
            if "com.android" not in txt and "android {" not in txt and "android{" not in txt:
                continue
            is_kts = fn.endswith(".kts")
            has_kotlin = "jetbrains.kotlin" in txt or "kotlinOptions" in txt
            if not has_kotlin:
                src_dir = os.path.join(root, "src")
                if os.path.isdir(src_dir):
                    for _r, _d, _f in os.walk(src_dir):
                        if any(x.endswith(".kt") for x in _f):
                            has_kotlin = True
                            break
            new_txt = txt
            if "compileOptions" in new_txt:
                new_txt = re.sub(r"(sourceCompatibility\s*=?\s*(?:JavaVersion\.)?)VERSION_[0-9_]+", r"\g<1>" + const, new_txt)
                new_txt = re.sub(r"(targetCompatibility\s*=?\s*(?:JavaVersion\.)?)VERSION_[0-9_]+", r"\g<1>" + const, new_txt)
            else:
                if is_kts:
                    block = ("\n    compileOptions {\n"
                             "        sourceCompatibility = JavaVersion." + const + "\n"
                             "        targetCompatibility = JavaVersion." + const + "\n"
                             "    }")
                else:
                    block = ("\n    compileOptions {\n"
                             "        sourceCompatibility JavaVersion." + const + "\n"
                             "        targetCompatibility JavaVersion." + const + "\n"
                             "    }")
                new_txt = re.sub(r"(android\s*\{)", r"\1" + block, new_txt, count=1)
            if has_kotlin:
                if "kotlinOptions" in new_txt:
                    new_txt = re.sub(r"(jvmTarget\s*=\s*)[\"'][0-9.]+[\"']", r"\g<1>\"" + target + "\"", new_txt)
                else:
                    if is_kts:
                        kblock = "\n    kotlinOptions {\n        jvmTarget = \"" + target + "\"\n    }"
                    else:
                        kblock = "\n    kotlinOptions {\n        jvmTarget = '" + target + "'\n    }"
                    new_txt = re.sub(r"(android\s*\{)", r"\1" + kblock, new_txt, count=1)
            if new_txt != txt:
                try:
                    with open(gp, "w", encoding="utf-8") as f:
                        f.write(new_txt)
                    print("Auto-Heal: Wrote JVM target " + target + " into " + gp)
                    fixed_any = True
                except Exception:
                    pass
    return fixed_any

LIBRARY_DEPENDENCIES = [
    ("androidx.room.", "androidx.room:room-runtime", ["androidx.room:room-runtime:2.6.1", "androidx.room:room-ktx:2.6.1"]),
    ("retrofit2.converter.gson.", "com.squareup.retrofit2:converter-gson", ["com.squareup.retrofit2:converter-gson:2.11.0", "com.google.code.gson:gson:2.11.0"]),
    ("retrofit2.", "com.squareup.retrofit2:retrofit", ["com.squareup.retrofit2:retrofit:2.11.0"]),
    ("com.google.gson.", "com.google.code.gson:gson", ["com.google.code.gson:gson:2.11.0"]),
    ("okhttp3.", "com.squareup.okhttp3:okhttp", ["com.squareup.okhttp3:okhttp:4.12.0"]),
    ("kotlinx.coroutines.", "org.jetbrains.kotlinx:kotlinx-coroutines-android", ["org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1"]),
    ("androidx.work.", "androidx.work:work-runtime", ["androidx.work:work-runtime-ktx:2.9.1"]),
    ("androidx.datastore.", "androidx.datastore:datastore", ["androidx.datastore:datastore-preferences:1.1.1"]),
    ("com.bumptech.glide.", "com.github.bumptech.glide:glide", ["com.github.bumptech.glide:glide:4.16.0"]),
    ("androidx.navigation.compose.", "androidx.navigation:navigation-compose", ["androidx.navigation:navigation-compose:2.8.5"]),
    ("androidx.lifecycle.viewmodel.", "androidx.lifecycle:lifecycle-viewmodel", ["androidx.lifecycle:lifecycle-viewmodel-ktx:2.8.7"]),
]

def heal_missing_dependencies(log_text):
    # AI-generated projects often import a library whose dependency was never
    # declared. Adding the import alone (heal_unresolved_*_symbols) cannot fix
    # that; the dependency itself must be added to the module build file.
    if not any(k in log_text for k in ("Unresolved reference", "does not exist", "cannot find symbol")):
        return False
    fixed_any = False
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge"}]
        gradle_name = None
        for cand in ("build.gradle.kts", "build.gradle"):
            if cand in files:
                gradle_name = cand
                break
        if gradle_name is None:
            continue
        gp = os.path.join(root, gradle_name)
        try:
            with open(gp, "r", encoding="utf-8", errors="ignore") as f:
                gtxt = f.read()
        except Exception:
            continue
        if "com.android" not in gtxt and "android {" not in gtxt and "android{" not in gtxt:
            continue
        used_prefixes = set()
        src_root = os.path.join(root, "src")
        if os.path.isdir(src_root):
            for sroot, sdirs, sfiles in os.walk(src_root):
                sdirs[:] = [d for d in sdirs if d != "build"]
                for sf in sfiles:
                    if sf.endswith((".kt", ".java")):
                        try:
                            with open(os.path.join(sroot, sf), "r", encoding="utf-8", errors="ignore") as f:
                                stxt = f.read()
                        except Exception:
                            continue
                        for prefix, _marker, _coords in LIBRARY_DEPENDENCIES:
                            if ("import " + prefix) in stxt:
                                used_prefixes.add(prefix)
        if not used_prefixes:
            continue
        is_kts = gradle_name.endswith(".kts")
        additions = []
        for prefix, marker, coords in LIBRARY_DEPENDENCIES:
            if prefix not in used_prefixes or marker in gtxt:
                continue
            for c in coords:
                ga = c.split(":")[0] + ":" + c.split(":")[1]
                if ga not in gtxt:
                    additions.append('    implementation("' + c + '")' if is_kts else "    implementation '" + c + "'")
        if not additions:
            continue
        m = re.search(r"^\s*dependencies\s*\{", gtxt, re.MULTILINE)
        if m:
            insert_at = gtxt.index("{", m.start()) + 1
            new_txt = gtxt[:insert_at] + "\n" + "\n".join(additions) + gtxt[insert_at:]
        else:
            new_txt = gtxt.rstrip() + "\n\ndependencies {\n" + "\n".join(additions) + "\n}\n"
        if new_txt != gtxt:
            try:
                with open(gp, "w", encoding="utf-8") as f:
                    f.write(new_txt)
                for a in additions:
                    print("Auto-Heal: Added missing dependency " + a.strip() + " to " + gp)
                fixed_any = True
            except Exception:
                pass
    return fixed_any

GRADLE_KNOWN_IDENTIFIERS = [
    "rootProject", "buildscript", "allprojects", "subprojects",
    "dependencies", "repositories", "configurations", "taskGraph",
    "tasks", "project", "gradle", "plugins", "ext", "register",
    "allTasks", "buildDir", "evaluationDependsOn",
]

def heal_gradle_truncated_identifiers(log_text):
    # A Gradle build file can arrive with the leading character of a token
    # eaten: "rootProject" shows up as "ootProject" and Gradle dies with
    # "Could not get unknown property 'ootProject'", or "tasks" as "asks"
    # with "Cannot get property 'asks' on null object". Proven cause in the
    # wild (2026-12-01, a generated Flutter project): the generator wrote
    # the two-character escape "\r" where a newline + the letter 'r'
    # belonged, and "\t" for newline + 't', fusing lines and eating the
    # letters. Restore a known Gradle identifier wherever its
    # one-letter-shorter tail appears as a bare token.
    names = set(re.findall(r"Could not get unknown property '([A-Za-z_][A-Za-z0-9_]*)'", log_text))
    names |= set(re.findall(r"Cannot get property '([A-Za-z_][A-Za-z0-9_]*)' on null object", log_text))
    if not names:
        return False
    tails = {}
    for ident in GRADLE_KNOWN_IDENTIFIERS:
        if ident[1:] in names:
            tails[ident[1:]] = ident
    if not tails:
        return False
    fixed_any = False
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge"}]
        for fn in files:
            if fn not in ("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"):
                continue
            gp = os.path.join(root, fn)
            try:
                with open(gp, "r", encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
            except Exception:
                continue
            new_txt = txt
            for tail, full in tails.items():
                new_txt = re.sub(r"(?<![A-Za-z0-9_.])" + re.escape(tail) + r"\b", full, new_txt)
            if new_txt != txt:
                try:
                    with open(gp, "w", encoding="utf-8") as f:
                        f.write(new_txt)
                    print(f"Auto-Heal: Restored truncated Gradle identifier(s) {sorted(tails.values())} in {gp}")
                    fixed_any = True
                except Exception:
                    pass
    return fixed_any

def _ver3(s):
    parts = []
    for chunk in str(s).split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])

def heal_flutter_toolchain_versions(log_text):
    # Flutter's version checker states the exact floor it wants, e.g.
    # "Your project's Gradle version (8.7.0) is lower than Flutter's minimum
    # supported version of 9.3.1" — and the same shape for the Android
    # Gradle Plugin and the Kotlin Gradle Plugin. Patch the project's pins
    # to the stated minimum so the NEXT attempt passes that check, whatever
    # Flutter version the CI happens to have installed that day.
    jobs = []
    m = re.search(r"Gradle version \([0-9.]+\) is lower than Flutter's minimum supported version of ([0-9.]+)", log_text)
    if m:
        jobs.append(("gradle", m.group(1)))
    m = re.search(r"Android Gradle Plugin version \([0-9.]+\) is lower than Flutter's minimum supported version of ([0-9.]+)", log_text)
    if m:
        jobs.append(("agp", m.group(1)))
    if re.search(r"requires a newer version of the Kotlin Gradle plugin", log_text) or re.search(r"Kotlin (?:Gradle Plugin )?version \([0-9.]+\) is lower than Flutter's minimum supported version of ([0-9.]+)", log_text):
        mk = re.search(r"Kotlin (?:Gradle Plugin )?version \([0-9.]+\) is lower than Flutter's minimum supported version of ([0-9.]+)", log_text)
        jobs.append(("kotlin", mk.group(1) if mk else "2.4.20"))
    if not jobs:
        return False
    fixed_any = False
    for kind, target in jobs:
        if kind == "gradle":
            for root, dirs, files in os.walk("."):
                dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge"}]
                if "gradle-wrapper.properties" in files:
                    wp = os.path.join(root, "gradle-wrapper.properties")
                    try:
                        with open(wp, "r", encoding="utf-8", errors="ignore") as f:
                            wtxt = f.read()
                        mm = re.search(r"gradle-([0-9][0-9A-Za-z.\-]*?)-(bin|all)\.zip", wtxt)
                        if mm and _ver3(mm.group(1)) < _ver3(target):
                            wtxt = wtxt[:mm.start(1)] + target + wtxt[mm.end(1):]
                            with open(wp, "w", encoding="utf-8") as f:
                                f.write(wtxt)
                            print("Auto-Heal: Raised Gradle wrapper to Flutter minimum " + target)
                            fixed_any = True
                    except Exception:
                        pass
        else:
            ids = ("com.android.application", "com.android.tools.build:gradle") if kind == "agp" else ("org.jetbrains.kotlin.android", "org.jetbrains.kotlin:kotlin-gradle-plugin")
            for root, dirs, files in os.walk("."):
                dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge"}]
                for fn in files:
                    if fn not in ("settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts"):
                        continue
                    gp = os.path.join(root, fn)
                    try:
                        with open(gp, "r", encoding="utf-8", errors="ignore") as f:
                            ctxt = f.read()
                    except Exception:
                        continue
                    orig = ctxt
                    for pid in ids:
                        pat = re.compile(r"(id\s*\(?\s*[\"']" + re.escape(pid) + r"[\"']\s*\)?\s*version\s*[\"'])([0-9][0-9A-Za-z.\-]*)[\"']")
                        mm = pat.search(ctxt)
                        if mm and _ver3(mm.group(2)) < _ver3(target):
                            ctxt = ctxt[:mm.start(2)] + target + ctxt[mm.end(2):]
                            break
                        pat2 = re.compile(r"(classpath\s*\(?\s*[\"']" + re.escape(pid) + r":)([0-9][0-9A-Za-z.\-]*)[\"']")
                        mm2 = pat2.search(ctxt)
                        if mm2 and _ver3(mm2.group(2)) < _ver3(target):
                            ctxt = ctxt[:mm2.start(2)] + target + ctxt[mm2.end(2):]
                            break
                    if kind == "kotlin":
                        mm3 = re.search(r"(kotlin_version\s*=\s*[\"'])([0-9][0-9A-Za-z.\-]*)[\"']", ctxt)
                        if mm3 and _ver3(mm3.group(2)) < _ver3(target):
                            ctxt = ctxt[:mm3.start(2)] + target + ctxt[mm3.end(2):]
                    if ctxt != orig:
                        try:
                            with open(gp, "w", encoding="utf-8") as f:
                                f.write(ctxt)
                            print("Auto-Heal: Raised " + kind + " pin to Flutter minimum " + target + " in " + gp)
                            fixed_any = True
                        except Exception:
                            pass
    return fixed_any

def main():
    if len(sys.argv) < 2 or not os.path.isfile(sys.argv[1]):
        sys.exit(1)
    with open(sys.argv[1], "r", encoding="utf-8", errors="ignore") as f:
        log_text = f.read()

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    fixed = False
    if heal_gradle_truncated_identifiers(log_text):
        fixed = True
    if heal_flutter_toolchain_versions(log_text):
        fixed = True
    if heal_missing_android_sdk(log_text):
        fixed = True
    if heal_unresolved_kotlin_symbols(log_text):
        fixed = True
    if heal_unresolved_java_symbols(log_text):
        fixed = True
    if heal_kotlin_source_errors(log_text):
        fixed = True
    if heal_manifests(log_text):
        fixed = True
    if heal_missing_namespaces(log_text):
        fixed = True
    if heal_r8_missing_classes(log_text):
        fixed = True
    if heal_gradle_and_state(log_text):
        fixed = True
    if heal_jvm_target_in_build_files(log_text):
        fixed = True
    if heal_missing_dependencies(log_text):
        fixed = True

    sys.exit(0 if fixed else 1)

if __name__ == "__main__":
    main()
