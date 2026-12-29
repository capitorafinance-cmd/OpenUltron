package com.ultron.phone

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class CreatorRulesTest {
    @Test fun framesFitTheVideo() {
        assertEquals(1080 to 1920, CreatorRules.frame("vertical", 1920, 1080))
        assertEquals(720 to 1280, CreatorRules.frame("vertical", 1280, 720)) // no bigger than it was
        assertEquals(1080 to 1920, CreatorRules.frame("fit", 3840, 2160))
        assertEquals(1080 to 1080, CreatorRules.frame("square", 1080, 1920))
        assertEquals(1920 to 1080, CreatorRules.frame("wide", 1080, 1920))
        assertNull(CreatorRules.frame("", 1920, 1080))
    }

    @Test fun cutsStayInsideTheVideo() {
        assertEquals(5_000L to 20_000L, CreatorRules.span(5_000, 20_000, 0, 60_000))
        assertEquals(5_000L to 60_000L, CreatorRules.span(5_000, 0, 0, 60_000))
        assertEquals(0L to 60_000L, CreatorRules.span(0, 90_000, 0, 60_000))
        assertEquals(50_000L to 60_000L, CreatorRules.span(0, 0, 10_000, 60_000))
        assertEquals(0L to 8_000L, CreatorRules.span(0, 0, 10_000, 8_000))
        assertNull(CreatorRules.span(70_000, 80_000, 0, 60_000))
        assertNull(CreatorRules.span(20_000, 5_000, 0, 60_000))
    }

    @Test fun wordsFitTheWidth() {
        assertEquals("Nobody tells you\nthis about chai", CreatorRules.wrap("Nobody tells you  this about chai"))
        assertEquals(4, CreatorRules.wrap("one two three four ".repeat(20)).lines().size)
    }

    @Test fun findsTheAppYouMean() {
        val apps = listOf("YouTube" to "yt", "YouTube Create" to "ytc", "Instagram" to "ig", "WhatsApp Business" to "wab", "InShot" to "is")
        assertEquals("yt", CreatorRules.pick("youtube", apps)?.second)
        assertEquals("wab", CreatorRules.pick("WhatsApp", apps)?.second)
        assertEquals("ytc", CreatorRules.pick("create", apps)?.second)
        assertNull(CreatorRules.pick("CapCut", apps))
        assertNull(CreatorRules.pick("", apps))
    }
}
