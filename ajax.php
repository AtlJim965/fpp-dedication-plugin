<?php
// Loads/saves the dedication text for content.php.
// Reached via plugin.php?plugin=fpp-dedication-plugin&page=ajax.php&nopage=1
// (deliberately not named api.php - that name is reserved by FPP).
$dedMedia = isset($settings['mediaDirectory']) ? $settings['mediaDirectory'] : '/home/fpp/media';
$dedDir = $dedMedia . '/plugindata/fpp-dedication-plugin';
$dedTextFile = $dedDir . '/dedication.txt';
$dedMaxLen = 20000;

header('Content-Type: application/json');
$dedAction = isset($_GET['action']) ? $_GET['action'] : 'load';

if ($dedAction === 'save') {
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
        http_response_code(405);
        echo json_encode(array('ok' => false, 'error' => 'POST required'));
        return;
    }
    $dedText = isset($_POST['text']) ? (string) $_POST['text'] : '';
    $dedText = str_replace(array("\r\n", "\r"), "\n", $dedText);
    if (strlen($dedText) > $dedMaxLen) {
        echo json_encode(array('ok' => false, 'error' => 'Text is too long (20,000 characters max).'));
        return;
    }
    if (strpos($dedText, "\0") !== false || !preg_match('//u', $dedText)) {
        echo json_encode(array('ok' => false, 'error' => 'Text must be plain UTF-8.'));
        return;
    }
    if (!is_dir($dedDir)) {
        @mkdir($dedDir, 0775, true);
    }
    $dedTmp = $dedTextFile . '.tmp';
    $dedOk = (@file_put_contents($dedTmp, $dedText, LOCK_EX) !== false) && @rename($dedTmp, $dedTextFile);
    echo json_encode(array('ok' => $dedOk, 'error' => $dedOk ? '' : 'Could not write the dedication text.'));
    return;
}

$dedStatus = @json_decode((string) @file_get_contents($dedDir . '/status.json'), true);
if (!is_array($dedStatus)) {
    $dedStatus = array();
}
$dedPid = (int) trim((string) @file_get_contents($dedDir . '/dedication.pid'));
$dedRunning = $dedPid > 0 && strpos((string) @file_get_contents("/proc/$dedPid/cmdline"), 'dedication.py') !== false;

echo json_encode(array(
    'ok' => true,
    'text' => file_exists($dedTextFile) ? (string) file_get_contents($dedTextFile) : '',
    'running' => $dedRunning,
    'lastRunSeconds' => isset($dedStatus['lastRunSeconds']) ? $dedStatus['lastRunSeconds'] : null,
    'screens' => isset($dedStatus['screens']) ? $dedStatus['screens'] : null
));
