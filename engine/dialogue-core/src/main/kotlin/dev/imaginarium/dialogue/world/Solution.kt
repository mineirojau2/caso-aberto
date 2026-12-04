package dev.imaginarium.dialogue.world

/** Outcome of [solveCase]. [path] is a replayable proof, in order. */
data class Solution(
    val solved: Boolean,
    val remaining: Set<String>,
    val path: List<String>,
    val reason: String,
)
