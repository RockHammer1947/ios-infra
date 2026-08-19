package com.rockhammerlabs.zhuangzi

enum class Division(val title: String) {
    Inner("Inner Chapters"),
    Outer("Outer Chapters"),
    Miscellaneous("Miscellaneous Chapters"),
}

data class ParableSummary(
    val id: String,
    val title: String,
    val chapterTitle: String,
    val division: Division,
    val themes: Set<String>,
    val people: Set<String>,
    val aliases: Set<String> = emptySet(),
    val estimatedMinutes: Int,
    val isFree: Boolean,
)

data class AtlasQuery(
    val text: String = "",
    val theme: String? = null,
    val person: String? = null,
    val division: Division? = null,
)

object ParableAtlas {
    fun filter(parables: List<ParableSummary>, query: AtlasQuery): List<ParableSummary> {
        val needle = query.text.trim()
        return parables.filter { parable ->
            val searchable = listOf(parable.title, parable.chapterTitle) + parable.aliases + parable.people
            val textMatches = needle.isEmpty() || searchable.any { it.contains(needle, ignoreCase = true) }
            textMatches &&
                (query.theme == null || query.theme in parable.themes) &&
                (query.person == null || query.person in parable.people) &&
                (query.division == null || query.division == parable.division)
        }.sortedBy(ParableSummary::title)
    }
}

data class OriginalTextDisclosure(val isExpanded: Boolean = false) {
    fun toggled() = copy(isExpanded = !isExpanded)
}

object DevelopmentCatalog {
    /** Metadata only; English prose remains blocked on the editorial gate. */
    val featured = listOf(
        ParableSummary(
            id = "zhuangzi.parable.butterfly-dream",
            title = "The Butterfly Dream",
            chapterTitle = "The Equality of Things",
            division = Division.Inner,
            themes = setOf("Transformation", "Perspective"),
            people = setOf("Zhuangzi", "Zhuang Zhou"),
            aliases = setOf("Butterfly Dream", "Chuang Tzu butterfly"),
            estimatedMinutes = 4,
            isFree = true,
        ),
        ParableSummary(
            id = "zhuangzi.parable.cook-ding",
            title = "Cook Ding",
            chapterTitle = "The Secret of Caring for Life",
            division = Division.Inner,
            themes = setOf("Skill", "Freedom"),
            people = setOf("Cook Ding", "Lord Wenhui"),
            aliases = setOf("Butcher Ding", "The Dexterous Butcher"),
            estimatedMinutes = 7,
            isFree = true,
        ),
        ParableSummary(
            id = "zhuangzi.parable.useless-tree",
            title = "The Useless Tree",
            chapterTitle = "Free and Easy Wandering",
            division = Division.Inner,
            themes = setOf("Usefulness", "Freedom"),
            people = setOf("Huizi", "Zhuangzi"),
            aliases = setOf("The Useless Gourd"),
            estimatedMinutes = 5,
            isFree = true,
        ),
        ParableSummary(
            id = "zhuangzi.parable.happy-fish",
            title = "The Happy Fish",
            chapterTitle = "Autumn Floods",
            division = Division.Outer,
            themes = setOf("Perspective", "Knowledge"),
            people = setOf("Zhuangzi", "Huizi"),
            aliases = setOf("Joy of Fish", "Hao River"),
            estimatedMinutes = 4,
            isFree = true,
        ),
        ParableSummary(
            id = "zhuangzi.parable.frog-in-the-well",
            title = "The Frog in the Well",
            chapterTitle = "Autumn Floods",
            division = Division.Outer,
            themes = setOf("Perspective", "Knowledge"),
            people = setOf("Frog", "Turtle"),
            aliases = setOf("Well Frog"),
            estimatedMinutes = 6,
            isFree = true,
        ),
    )
}
