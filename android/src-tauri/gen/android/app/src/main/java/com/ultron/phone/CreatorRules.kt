package com.ultron.phone

/** The video helper's sums: no Android in them, so CreatorRulesTest checks them on any PC. */
object CreatorRules {
    const val SHORTEST = 500L // milliseconds

    /** The finished picture for a shape, or null to leave it as it is. Never bigger than the video deserves. */
    fun frame(shape: String, width: Int, height: Int): Pair<Int, Int>? {
        val small = minOf(width, height) < 1000
        val side = if (small) 720 else 1080
        val long = if (small) 1280 else 1920
        return when (shape) {
            "vertical", "fit" -> side to long
            "square" -> side to side
            "wide" -> long to side
            else -> null
        }
    }

    /** From and to in milliseconds, inside the video. [last] keeps only that much of its end. Null when nothing is left. */
    fun span(from: Long, to: Long, last: Long, length: Long): Pair<Long, Long>? {
        val start = if (last > 0) (length - last).coerceAtLeast(0) else from.coerceAtLeast(0)
        val end = if (last > 0 || to <= 0) length else to.coerceAtMost(length)
        return (start to end).takeIf { end - start >= SHORTEST }
    }

    /** Words for on top of the video: short lines, four at most. */
    fun wrap(text: String, most: Int = 18): String {
        val lines = ArrayList<String>()
        for (word in text.trim().split(Regex("\\s+"))) {
            val last = lines.lastOrNull()
            if (last != null && last.length + 1 + word.length <= most) lines[lines.size - 1] = "$last $word" else lines.add(word)
        }
        return lines.take(4).joinToString("\n")
    }

    /** Which of the apps that take this file is meant: the whole name first, then one that starts with it, then one that holds it. */
    fun pick(name: String, apps: List<Pair<String, String>>): Pair<String, String>? {
        val want = name.trim().lowercase()
        if (want.length < 2) return null
        return apps.firstOrNull { it.first.lowercase() == want }
            ?: apps.filter { it.first.lowercase().startsWith("$want ") }.minByOrNull { it.first.length }
            ?: apps.filter { want in it.first.lowercase() }.minByOrNull { it.first.length }
    }
}
