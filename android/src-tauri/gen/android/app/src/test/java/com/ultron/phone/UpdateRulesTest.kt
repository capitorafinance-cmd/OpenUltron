package com.ultron.phone

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class UpdateRulesTest {
    private val sha = "c49f7dd94f9f6034e79bed9a17df50cc023680cf841a0a92f2c79ed4ee771b2d"
    private val base = "https://github.com/codeWithNitish01/OpenUltron/releases/download"

    @Test fun onlyThisProjectsReleases() {
        assertTrue(UpdateRules.allowed("$base/android-v1.0.4-test/Ultron-1.0.4-test-arm64.apk", sha, "codeWithNitish01/OpenUltron"))
        for (url in listOf(
            "http://github.com/codeWithNitish01/OpenUltron/releases/download/android-v1.0.4-test/a.apk",
            "https://github.com.evil.com/codeWithNitish01/OpenUltron/releases/download/android-v1/a.apk",
            "https://github.com/someone/OpenUltron/releases/download/android-v1/a.apk",
            "$base/v1.0.4/a.apk",
            "$base/android-v1/../../../../../someone/else/a.apk",
            "$base/android-v1/a.apk?x=/b.apk",
            "$base/android-v1/a.zip",
        )) assertFalse(url, UpdateRules.allowed(url, sha, "codeWithNitish01/OpenUltron"))
    }

    @Test fun aForkUpdatesFromItself() {
        val mine = "https://github.com/me/MyUltron/releases/download/android-v1.0.12/MyUltron-1.0.12-arm64.apk"
        assertTrue(UpdateRules.allowed(mine, sha, "me/MyUltron"))
        assertFalse(UpdateRules.allowed(mine, sha, "codeWithNitish01/OpenUltron"))
        assertFalse(UpdateRules.allowed(mine.replace("MyUltron/", "MyxUltron/"), sha, "me/My.Ultron")) // the dot is a dot
    }

    @Test fun neverWithoutAFingerprint() {
        assertFalse(UpdateRules.allowed("$base/android-v1.0.4-test/a.apk", "", "codeWithNitish01/OpenUltron"))
        assertFalse(UpdateRules.allowed("$base/android-v1.0.4-test/a.apk", sha.drop(1), "codeWithNitish01/OpenUltron"))
    }
}
