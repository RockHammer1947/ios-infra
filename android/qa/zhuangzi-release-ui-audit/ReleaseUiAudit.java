package com.rockhammerlabs.zhuangzi.localaudit;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Rect;
import android.net.ConnectivityManager;
import android.media.AudioManager;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.InputDevice;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileInputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.security.MessageDigest;
import org.json.JSONArray;
import org.json.JSONObject;

/** Black-box audit: no app, AndroidX, Compose, JUnit or Kotlin class dependencies. */
public final class ReleaseUiAudit extends Instrumentation {
    private Bundle arguments;
    @Override public void onCreate(Bundle args) { arguments = args; start(); }
    @Override public void onStart() {
        Bundle report = new Bundle();
        try {
            check("true".equals(arguments.getString("localEmulatorAudit")), "Explicit emulator opt-in required");
            check("ranchu".equals(Build.HARDWARE) || "goldfish".equals(Build.HARDWARE), "Only an owned emulator is allowed");
            check("com.rockhammerlabs.zhuangzi".equals(getTargetContext().getPackageName()), "Wrong target package");
            audit();
            report.putString("stream", "\nOK (release black-box phase: " + arguments.getString("phase", "full") + ")\n");
            finish(Activity.RESULT_OK, report);
        } catch (Throwable failure) {
            java.io.StringWriter trace = new java.io.StringWriter();
            failure.printStackTrace(new java.io.PrintWriter(trace));
            report.putString("stream", "\nFAILED\n" + trace);
            finish(Activity.RESULT_CANCELED, report);
        }
    }

    private void audit() throws Exception {
        Context context = getTargetContext();
        String target = context.getPackageName();
        context.startActivity(new Intent(Intent.ACTION_MAIN).setClassName(target, target + ".MainActivity")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK));
        JSONObject firstChapter = new JSONObject(asset("zhuangzi-english-review.en-US.json"))
            .getJSONArray("chapters").getJSONObject(0);
        String title = firstChapter.getString("title");
        String firstStory = new JSONArray(asset("zhuangzi-stories.json"))
            .getJSONObject(0).getJSONObject("en").getString("title");
        String phase = arguments.getString("phase", "full");
        waitFor("Choose any three chapters free");
        capture("01-chapters");
        click("01 · " + title);
        if (!phase.equals("resume") && !phase.equals("offline")) click("Choose this chapter · 3");
        waitFor("Listen");
        capture("02-text");

        if (phase.equals("resume")) {
            check(verifiedFirstChunk(), "Interrupted process lost its verified public model prefix");
            status("RESUME verified first model chunk still matches manifest SHA-256");
            click("Listen");
        } else if (phase.equals("offline")) {
            ConnectivityManager network = context.getSystemService(ConnectivityManager.class);
            waitUntil(15_000, () -> network.getActiveNetwork() == null);
            status("OFFLINE_PRECONDITION active default network is absent before playback");
            click("Listen");
        } else {
            // The host clears only this owned AVD's local data before prepare.
            click("Listen");
            waitFor("Prepare your English voice");
            capture("qa-first-use-consent");
            click("Not now");
            waitFor("Listen");
            check(!visible("Pause"), "Declining consent must not start narration");
            click("Listen");
            click("Download and prepare voice");
            waitUntil(15_000, () -> visiblePrefix("Preparing voice · "));
            capture("qa-voice-preparation");
            if (phase.equals("prepare")) {
                waitUntil(30_000, this::verifiedFirstChunk);
                check(!modelReleaseDirectory().isDirectory(), "Download finished before interruption checkpoint");
                status("INTERRUPT_POINT first model chunk matches manifest SHA-256; preparation is incomplete");
                return;
            }
        }
        waitFor("Pause", 240_000);
        SystemClock.sleep(2_000);
        capture("05-listen");
        click("Pause");
        waitFor("Resume");
        SystemClock.sleep(400);
        check(visible("Resume"), "Pause state must remain stable");
        click("Resume");
        waitFor("Pause");

        click("Reflection");
        waitFor("Listen");
        check(!visible("Pause"), "Changing the reading layer must stop playback");
        if (phase.equals("offline")) {
            status("OFFLINE narration, pause/resume and layer cancellation passed with host-disabled Wi-Fi/mobile data");
            return;
        }
        capture("03-reflection");
        click("Stories");
        waitFor(firstStory);
        capture("04-story-list");
        click(firstStory);
        capture("06-story");
        scrollTo("The wisdom in the story");
        capture("07-wisdom");
        sendKeyDownUpSync(KeyEvent.KEYCODE_BACK);
        waitFor("Choose any three chapters free");

        click("01 · " + title);
        if (visible("☆")) click("☆");
        waitFor("★");
        sendKeyDownUpSync(KeyEvent.KEYCODE_BACK);
        click("Saved");
        waitFor("01 · " + title);
        capture("qa-saved-chapter");
        click("Settings");
        waitFor("English voice");
        for (String voice : new String[] {"American", "British", "Indian", "Australian"}) waitFor(voice);
        capture("08-voices");
        AudioManager audio = context.getSystemService(AudioManager.class);
        for (String voice : new String[] {"British", "Indian", "Australian", "American"}) {
            click(voice);
            waitFor("Stop preview", 30_000);
            waitUntil(30_000, audio::isMusicActive);
            status("VOICE_PREVIEW_PLAYING " + voice + "; AudioManager confirms media playback");
            check(!visible("Voice preview failed. Choose a voice to try again."), "Release voice preview failed: " + voice);
            click("Stop preview");
            waitUntil(5_000, () -> !audio.isMusicActive());
        }
        scrollTo("Third-Party Notices");
        click("Third-Party Notices");
        waitFor("Close");
        for (int i = 0; i < 4; i++) scroll(true);
        capture("qa-third-party-notices");
        click("Close");
        click("Wander");
        for (int i = 0; i < 30 && !visible("Choose any three chapters free"); i++) scroll(false);
        waitFor("Choose any three chapters free");
        status("reading/narration passed: playback, pause/resume, layer cancellation, story/wisdom, bookmark, four actual voice previews, long notices; first-use consent is covered only in prepare/full phase");
    }

    private String asset(String name) throws Exception {
        try (InputStream input = getTargetContext().getAssets().open(name)) {
            return new String(input.readAllBytes(), StandardCharsets.UTF_8);
        }
    }
    private File modelReleaseDirectory() {
        return new File(getTargetContext().getNoBackupFilesDir(), "tts-models/releases/melo-en-fp32-v1");
    }
    private boolean verifiedFirstChunk() {
        try {
            JSONObject manifest = new JSONObject(asset("melo-en-fp32-v1.json"));
            JSONObject model = manifest.getJSONArray("files").getJSONObject(0);
            JSONObject chunk = model.getJSONArray("chunks").getJSONObject(0);
            long length = chunk.getLong("size");
            File base = modelReleaseDirectory().isDirectory() ? modelReleaseDirectory() :
                new File(getTargetContext().getNoBackupFilesDir(), "tts-models/staging/" + manifest.getString("release"));
            File file = new File(base, model.getString("name"));
            if (file.length() < length || chunk.getLong("offset") != 0) return false;
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            try (FileInputStream input = new FileInputStream(file)) {
                byte[] buffer = new byte[64 * 1024];
                while (length > 0) {
                    int count = input.read(buffer, 0, (int) Math.min(buffer.length, length));
                    if (count < 0) return false;
                    digest.update(buffer, 0, count);
                    length -= count;
                }
            }
            StringBuilder hash = new StringBuilder();
            for (byte value : digest.digest()) hash.append(String.format(java.util.Locale.ROOT, "%02x", value & 0xff));
            return hash.toString().equals(chunk.getString("sha256"));
        } catch (Exception error) { throw new AssertionError("Cannot verify staging checkpoint", error); }
    }
    private List<AccessibilityNodeInfo> nodes() {
        List<AccessibilityNodeInfo> result = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 33) getUiAutomation().clearCache();
        AccessibilityNodeInfo root = getUiAutomation().getRootInActiveWindow();
        if (root != null) visit(root, result);
        return result;
    }
    private void visit(AccessibilityNodeInfo node, List<AccessibilityNodeInfo> result) {
        result.add(node);
        for (int i = 0; i < node.getChildCount(); i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            if (child != null) visit(child, result);
        }
    }
    private AccessibilityNodeInfo find(String text) {
        for (AccessibilityNodeInfo node : nodes()) {
            if (node.isVisibleToUser() && node.getText() != null && text.contentEquals(node.getText())) return node;
        }
        return null;
    }
    private boolean visible(String text) { return find(text) != null; }
    private boolean visiblePrefix(String prefix) {
        for (AccessibilityNodeInfo node : nodes()) {
            if (node.isVisibleToUser() && node.getText() != null && node.getText().toString().startsWith(prefix)) return true;
        }
        return false;
    }
    private interface Condition { boolean met(); }
    private void waitUntil(long timeout, Condition condition) {
        long end = SystemClock.elapsedRealtime() + timeout;
        while (SystemClock.elapsedRealtime() < end) {
            if (condition.met()) return;
            SystemClock.sleep(150);
        }
        StringBuilder texts = new StringBuilder();
        for (AccessibilityNodeInfo node : nodes()) if (node.isVisibleToUser() && node.getText() != null) texts.append(node.getText()).append(" | ");
        throw new AssertionError("UI timeout. Visible: " + texts.toString().substring(0, Math.min(3_000, texts.length())));
    }
    private void waitFor(String text) { waitFor(text, 15_000); }
    private void waitFor(String text, long timeout) { waitUntil(timeout, () -> visible(text)); }
    private void click(String text) {
        waitFor(text);
        AccessibilityNodeInfo node = find(text);
        while (node != null && !node.isClickable()) node = node.getParent();
        check(node != null && node.isEnabled(), "No enabled click target for " + text);
        check(node.performAction(AccessibilityNodeInfo.ACTION_CLICK), "Click rejected: " + text);
        SystemClock.sleep(350);
    }
    private boolean scroll(boolean forward) {
        AccessibilityNodeInfo scroller = null;
        long largest = 0;
        for (AccessibilityNodeInfo node : nodes()) {
            if (!node.isVisibleToUser() || !node.isScrollable()) continue;
            Rect bounds = new Rect();
            node.getBoundsInScreen(bounds);
            long area = (long) bounds.height() * bounds.width();
            if (area > largest) { largest = area; scroller = node; }
        }
        boolean result = scroller != null && scroller.performAction(forward ? AccessibilityNodeInfo.ACTION_SCROLL_FORWARD : AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD);
        // Compose may expose a giant expanded lazy item without a working
        // accessibility scroll action. Exercise its real touch handling instead.
        if (!result) {
            AccessibilityNodeInfo root = getUiAutomation().getRootInActiveWindow();
            check(root != null && getTargetContext().getPackageName().contentEquals(root.getPackageName()), "Refuse gesture outside the target app");
            Rect bounds = new Rect();
            root.getBoundsInScreen(bounds);
            float x = bounds.exactCenterX();
            float start = bounds.top + bounds.height() * (forward ? 0.73f : 0.36f);
            float end = bounds.top + bounds.height() * (forward ? 0.36f : 0.73f);
            long down = SystemClock.uptimeMillis();
            touch(down, down, MotionEvent.ACTION_DOWN, x, start);
            for (int i = 1; i <= 18; i++) {
                SystemClock.sleep(15);
                touch(down, SystemClock.uptimeMillis(), MotionEvent.ACTION_MOVE, x, start + (end - start) * i / 18);
            }
            touch(down, SystemClock.uptimeMillis(), MotionEvent.ACTION_UP, x, end);
            result = true;
        }
        SystemClock.sleep(300);
        return result;
    }
    private void touch(long down, long time, int action, float x, float y) {
        MotionEvent event = MotionEvent.obtain(down, time, action, x, y, 0);
        event.setSource(InputDevice.SOURCE_TOUCHSCREEN);
        check(getUiAutomation().injectInputEvent(event, true), "Emulator touch event rejected");
        event.recycle();
    }
    private void scrollTo(String text) {
        for (int i = 0; i < 30; i++) {
            if (visible(text)) return;
            check(scroll(true), "Cannot scroll to " + text);
            if (i < 6) {
                for (AccessibilityNodeInfo node : nodes()) {
                    if (node.getText() != null && node.getText().toString().contains(text)) {
                        Rect bounds = new Rect(); node.getBoundsInScreen(bounds);
                        status("SCROLL_NODE " + text + " visible=" + node.isVisibleToUser() + " bounds=" + bounds + " text=" + node.getText().toString().substring(0, Math.min(160, node.getText().length())));
                    }
                }
            }
        }
        throw new AssertionError("Could not reach " + text);
    }
    private void capture(String name) throws Exception {
        SystemClock.sleep(450);
        Bitmap bitmap = getUiAutomation().takeScreenshot();
        check(bitmap != null && bitmap.getWidth() == 1080 && bitmap.getHeight() == 1920, "Unexpected screenshot dimensions");
        File directory = getTargetContext().getExternalFilesDir("local-release-audit");
        check(directory != null && (directory.isDirectory() || directory.mkdirs()), "Screenshot directory unavailable");
        File file = new File(directory, name + ".png");
        try (FileOutputStream output = new FileOutputStream(file)) { check(bitmap.compress(Bitmap.CompressFormat.PNG, 100, output), "PNG encoding failed"); }
        bitmap.recycle();
        status("SCREENSHOT " + file.getAbsolutePath());
    }
    private void status(String message) {
        Bundle output = new Bundle();
        output.putString("stream", "LOCAL_RELEASE_UI_AUDIT: " + message + "\n");
        sendStatus(1, output);
    }
    private static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
}
