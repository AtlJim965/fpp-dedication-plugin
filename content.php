<?php
// Note: for 'number' inputs, PrintSettingTextSaved() uses its maxlength and size
// arguments as the input's max and min. Keep them in step with the clamps in
// dedication.py. Color settings are stored as hex without '#' (FPP's color picker).
$dedPlugin = 'fpp-dedication-plugin';
$dedLayouts = array(
    'Block stays centered (bigger text)' => 'block',
    'Typing line stays centered' => 'center'
);
?>
<div class="container-fluid px-0">
    <fieldset class="border rounded p-2">
        <legend>Dedication Text</legend>
        <p class="text-body-secondary mb-2">A line break starts a new line on the matrix. A blank line starts a new screen. Start a line with <code>[center]</code> to center it, or <code>[size=24]</code> to give that line its own font size (tags can be combined: <code>[center][size=40]WELCOME</code>).
            A line <code>[image]name</code> shows that picture on the left, with the following lines typed beside it, until the next blank line.</p>
        <textarea id="dedicationText" class="form-control font-monospace" rows="10" maxlength="20000"></textarea>
        <div class="d-flex flex-wrap gap-2 mt-2">
            <button type="button" class="buttons btn-success" onclick="dedicationSave();">Save Text</button>
            <button type="button" class="buttons" onclick="dedicationCommand('Dedication - Play', ['false']);">Play Now</button>
            <button type="button" class="buttons" onclick="dedicationCommand('Dedication - Stop', []);">Stop</button>
        </div>
        <div id="dedicationStatus" class="small text-body-secondary mt-2"></div>
    </fieldset>

    <fieldset class="border rounded p-2 mt-2">
        <legend>Pictures</legend>
        <p class="text-body-secondary mb-2">Upload a photo, then put its tag on its own line in the text, for example:<br />
            <code>[image]Mom</code><br /><code>[center]Mary Smith</code><br /><code>[center]1945 - 2019</code><br />
            Photos fit a square of the <i>Picture size</i> setting below. To size one photo on its own, use <code>[image size=40]Mom</code>. For a full-screen picture such as a logo banner, use <code>[image full]Banner</code> on its own line; it gets a screen to itself.
            Close-up head-and-shoulders pictures work best.</p>
        <div class="d-flex flex-wrap gap-2 align-items-center">
            <input type="file" id="dedicationImageFile" class="form-control w-auto mw-100" accept="image/jpeg,image/png,image/gif,image/webp,image/bmp">
            <button type="button" class="buttons btn-success" onclick="dedicationUpload();">Upload Picture</button>
        </div>
        <div id="dedicationImages" class="d-flex flex-wrap gap-2 mt-2"></div>
    </fieldset>

    <fieldset class="border rounded p-2 mt-2">
        <legend>Display Settings</legend>
        <p class="text-body-secondary mb-2">Changes apply the next time the dedication plays.</p>
        <div class="row g-2 align-items-center">
            <div class="col-12 col-md-4">Overlay model name</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('ModelName', 0, 0, 64, 32, $dedPlugin, 'LED Panels'); ?></div>

            <div class="col-12 col-md-4">Layout</div>
            <div class="col-12 col-md-8"><?php PrintSettingSelect('Layout', 'Anchor', 0, 0, 'block', $dedLayouts, $dedPlugin); ?></div>

            <div class="col-12 col-md-4">Lines per screen</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('MaxLines', 0, 0, 10, 1, $dedPlugin, '3', '', '', 'number'); ?></div>

            <div class="col-12 col-md-4">Font size in pixels (0 = largest that fits)</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('FontSize', 0, 0, 64, 0, $dedPlugin, '0', '', '', 'number'); ?></div>

            <div class="col-12 col-md-4">Picture size in pixels (0 = matrix height)</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('PictureSize', 0, 0, 128, 0, $dedPlugin, '0', '', '', 'number', array('step' => 4)); ?></div>

            <div class="col-12 col-md-4">Line colors (repeat in this order)</div>
            <div class="col-12 col-md-8 d-flex flex-wrap gap-2">
                <?php PrintSettingTextSaved('Color1', 0, 0, 6, 6, $dedPlugin, 'ff0000', '', '', 'color'); ?>
                <?php PrintSettingTextSaved('Color2', 0, 0, 6, 6, $dedPlugin, 'ffffff', '', '', 'color'); ?>
                <?php PrintSettingTextSaved('Color3', 0, 0, 6, 6, $dedPlugin, '00c800', '', '', 'color'); ?>
            </div>

            <div class="col-12 col-md-4">Typing speed (ms per character)</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('CharDelayMs', 0, 0, 2000, 0, $dedPlugin, '60', '', '', 'number', array('step' => 10)); ?></div>

            <div class="col-12 col-md-4">Slide-up time (ms)</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('ScrollMs', 0, 0, 5000, 0, $dedPlugin, '350', '', '', 'number', array('step' => 50)); ?></div>

            <div class="col-12 col-md-4">Reading pause (seconds)</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('PagePauseSec', 0, 0, 120, 0, $dedPlugin, '5', '', '', 'number'); ?></div>

            <div class="col-12 col-md-4">Blank time between screens (ms)</div>
            <div class="col-12 col-md-8"><?php PrintSettingTextSaved('ClearPauseMs', 0, 0, 10000, 0, $dedPlugin, '600', '', '', 'number', array('step' => 100)); ?></div>
        </div>
    </fieldset>
</div>

<script>
var dedicationAjax = 'plugin.php?plugin=fpp-dedication-plugin&page=ajax.php&nopage=1';

function dedicationShowStatus(d) {
    var parts = [];
    parts.push(d.running ? 'Playing now.' : 'Not playing.');
    if (d.lastRunSeconds !== null && d.lastRunSeconds !== undefined) {
        parts.push('Last full play took ' + d.lastRunSeconds + ' seconds (' + d.screens +
            ' screens). Use at least that long for a playlist Pause after "Dedication - Play".');
    }
    $('#dedicationStatus').text(parts.join(' '));
}

function dedicationLoad(withText) {
    $.get(dedicationAjax + '&action=load', function (d) {
        if (withText) {
            $('#dedicationText').val(d.text);
        }
        dedicationShowStatus(d);
    }, 'json');
}

function dedicationSave() {
    $.post(dedicationAjax + '&action=save', { text: $('#dedicationText').val() }, function (d) {
        if (d.ok) {
            $.jGrowl('Dedication text saved', { themeState: 'success' });
        } else {
            $.jGrowl(d.error || 'Save failed', { themeState: 'danger' });
        }
    }, 'json').fail(function () {
        $.jGrowl('Save failed', { themeState: 'danger' });
    });
}

function dedicationCommand(name, args) {
    $.ajax({
        url: 'api/command/' + encodeURIComponent(name),
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(args),
        success: function () {
            $.jGrowl(name + ' sent', { themeState: 'success' });
            setTimeout(function () { dedicationLoad(false); }, 1500);
        },
        error: function () {
            $.jGrowl(name + ' failed. If you just installed the plugin, restart FPPD first.', { themeState: 'danger' });
        }
    });
}

function dedicationImages() {
    $.get(dedicationAjax + '&action=list', function (d) {
        var box = $('#dedicationImages').empty();
        if (!d.images || !d.images.length) {
            box.append($('<span class="text-body-secondary">').text('No pictures uploaded yet.'));
            return;
        }
        d.images.forEach(function (name) {
            var tag = '[image]' + name.replace(/\.[^.]+$/, '');
            var card = $('<div class="border rounded p-2 text-center">');
            card.append($('<img class="img-fluid d-block mx-auto" style="max-height: 5rem;" alt="">')
                .attr('src', dedicationAjax + '&action=image&name=' + encodeURIComponent(name) + '&t=' + Date.now()));
            card.append($('<div class="small mt-1">').append($('<code>').text(tag)));
            card.append($('<button type="button" class="buttons btn-sm mt-1">').text('Delete')
                .on('click', function () { dedicationDeleteImage(name); }));
            box.append(card);
        });
    }, 'json');
}

function dedicationUpload() {
    var f = $('#dedicationImageFile')[0].files[0];
    if (!f) {
        $.jGrowl('Choose a picture first', { themeState: 'danger' });
        return;
    }
    var fd = new FormData();
    fd.append('image', f);
    $.ajax({
        url: dedicationAjax + '&action=upload', type: 'POST', data: fd,
        processData: false, contentType: false, dataType: 'json',
        success: function (d) {
            if (d.ok) {
                $.jGrowl('Uploaded. Use [image]' + d.name.replace(/\.[^.]+$/, '') + ' in the text.', { themeState: 'success' });
                $('#dedicationImageFile').val('');
                dedicationImages();
            } else {
                $.jGrowl(d.error || 'Upload failed', { themeState: 'danger' });
            }
        },
        error: function () { $.jGrowl('Upload failed', { themeState: 'danger' }); }
    });
}

function dedicationDeleteImage(name) {
    if (!confirm('Delete ' + name + '?')) {
        return;
    }
    $.post(dedicationAjax + '&action=delete', { name: name }, function (d) {
        $.jGrowl(d.ok ? 'Picture deleted' : (d.error || 'Delete failed'), { themeState: d.ok ? 'success' : 'danger' });
        dedicationImages();
    }, 'json');
}

$(function () {
    dedicationLoad(true);
    dedicationImages();
    setInterval(function () { dedicationLoad(false); }, 5000);
});
</script>
