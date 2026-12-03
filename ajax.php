<?php
// Loads/saves the dedication text for content.php.
// Reached via plugin.php?plugin=fpp-dedication-plugin&page=ajax.php&nopage=1
// (deliberately not named api.php - that name is reserved by FPP).
$dedMedia = isset($settings['mediaDirectory']) ? $settings['mediaDirectory'] : '/home/fpp/media';
$dedDir = $dedMedia . '/plugindata/fpp-dedication-plugin';
$dedTextFile = $dedDir . '/dedication.txt';
$dedMaxLen = 20000;
$dedImgDir = $dedDir . '/images';
$dedImgMax = 10 * 1024 * 1024;
$dedImgNameRe = '/^[A-Za-z0-9_-]+\.(jpg|png|gif|webp|bmp)$/';
$dedImgMime = array('jpg' => 'image/jpeg', 'png' => 'image/png', 'gif' => 'image/gif',
    'webp' => 'image/webp', 'bmp' => 'image/bmp');

$dedAction = isset($_GET['action']) ? $_GET['action'] : 'load';

// Serve an uploaded picture (thumbnails on the settings page)
if ($dedAction === 'image') {
    $dedName = isset($_GET['name']) ? (string) $_GET['name'] : '';
    $dedPath = $dedImgDir . '/' . $dedName;
    if (!preg_match($dedImgNameRe, $dedName, $dedM) || !is_file($dedPath)) {
        http_response_code(404);
        return;
    }
    header('Content-Type: ' . $dedImgMime[$dedM[1]]);
    header('Cache-Control: no-cache');
    readfile($dedPath);
    return;
}

header('Content-Type: application/json');

if ($dedAction === 'list') {
    $dedList = array();
    foreach ((array) @scandir($dedImgDir) as $dedF) {
        if (preg_match($dedImgNameRe, (string) $dedF)) {
            $dedList[] = $dedF;
        }
    }
    echo json_encode(array('ok' => true, 'images' => $dedList));
    return;
}

if ($dedAction === 'upload' || $dedAction === 'delete') {
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
        http_response_code(405);
        echo json_encode(array('ok' => false, 'error' => 'POST required'));
        return;
    }
}

if ($dedAction === 'upload') {
    $dedFile = isset($_FILES['image']) ? $_FILES['image'] : null;
    if (!$dedFile || $dedFile['error'] !== UPLOAD_ERR_OK || !is_uploaded_file($dedFile['tmp_name'])) {
        echo json_encode(array('ok' => false, 'error' => 'Upload failed. Pictures can be up to 10 MB.'));
        return;
    }
    if ($dedFile['size'] > $dedImgMax) {
        echo json_encode(array('ok' => false, 'error' => 'Picture is too large (10 MB max).'));
        return;
    }
    // Trust the file's contents, not its name
    $dedInfo = @getimagesize($dedFile['tmp_name']);
    $dedTypes = array(IMAGETYPE_JPEG => 'jpg', IMAGETYPE_PNG => 'png', IMAGETYPE_GIF => 'gif',
        IMAGETYPE_BMP => 'bmp');
    if (defined('IMAGETYPE_WEBP')) {
        $dedTypes[IMAGETYPE_WEBP] = 'webp';
    }
    if (!$dedInfo || !isset($dedTypes[$dedInfo[2]])) {
        echo json_encode(array('ok' => false, 'error' => 'That file is not a JPG, PNG, GIF, WebP or BMP picture.'));
        return;
    }
    $dedBase = preg_replace('/[^A-Za-z0-9_-]+/', '_', pathinfo((string) $dedFile['name'], PATHINFO_FILENAME));
    $dedBase = substr(trim($dedBase, '_-'), 0, 60);
    if ($dedBase === '') {
        $dedBase = 'picture';
    }
    $dedName = $dedBase . '.' . $dedTypes[$dedInfo[2]];
    if (!is_dir($dedImgDir)) {
        @mkdir($dedImgDir, 0775, true);
    }
    $dedOk = @move_uploaded_file($dedFile['tmp_name'], $dedImgDir . '/' . $dedName);
    echo json_encode(array('ok' => $dedOk, 'name' => $dedName,
        'error' => $dedOk ? '' : 'Could not save the picture.'));
    return;
}

if ($dedAction === 'delete') {
    $dedName = isset($_POST['name']) ? (string) $_POST['name'] : '';
    $dedOk = preg_match($dedImgNameRe, $dedName) && is_file($dedImgDir . '/' . $dedName)
        && @unlink($dedImgDir . '/' . $dedName);
    echo json_encode(array('ok' => (bool) $dedOk, 'error' => $dedOk ? '' : 'Could not delete the picture.'));
    return;
}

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
