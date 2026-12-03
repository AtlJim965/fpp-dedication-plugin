<div class="mt-2">
    <fieldset class="border rounded p-2">
        <legend>Dedication Plugin Help</legend>
        <div class="p-2">
            <p>Types a dedication onto a Pixel Overlay model (such as an LED matrix) letter by letter.
            Each line wraps on whole words; when a line fills, the lines above slide up and typing continues.
            After a full screen it pauses so people can read it, clears, and carries on through the text.</p>
            <p><b>Setup:</b> go to <i>Content Setup &rarr; Dedication</i>, enter your text, set the overlay model name,
            and press <i>Save Text</i>. Use <i>Play Now</i> to try it.</p>
            <p><b>Text tags:</b> start a line with <code>[center]</code> to center it, or <code>[size=N]</code> to set that line's font size (combine them: <code>[center][size=40]WELCOME</code>). Upload a photo under <i>Pictures</i>,
            then a line <code>[image]name</code> (or <code>[image size=40]name</code> for a specific size, or <code>[image full]name</code> for a full-screen picture on its own screen) shows it on the left with the following lines typed beside it, until the next blank line.</p>
            <p><b>In a playlist:</b> add a <i>Command</i> entry, <i>Dedication - Play</i>, followed by a <i>Pause</i>
            entry at least as long as the play time shown on the settings page. Check <i>Repeat</i> to keep it
            running until <i>Dedication - Stop</i> is sent.</p>
            <p><b>Log:</b> File Manager &rarr; Logs &rarr; plugin-fpp-dedication-plugin.log</p>
        </div>
    </fieldset>

    <fieldset class="border rounded p-2 mt-2">
        <legend>Plugin Info</legend>
        <div class="p-2">
            Developed by AtlJim965<br />
            <a href="https://github.com/AtlJim965/fpp-dedication-plugin" target="_blank" rel="noopener">Git Repository</a><br />
            <a href="https://github.com/AtlJim965/fpp-dedication-plugin/issues" target="_blank" rel="noopener">Bug Reporter</a>
        </div>
    </fieldset>
</div>
