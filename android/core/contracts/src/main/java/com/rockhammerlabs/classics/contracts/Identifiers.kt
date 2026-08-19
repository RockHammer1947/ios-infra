package com.rockhammerlabs.classics.contracts

import kotlinx.serialization.Serializable

private fun requireStableIdentifier(value: String): String {
    require(value.isNotBlank()) { "Stable identifiers must not be blank" }
    require(value.none(Char::isWhitespace)) { "Stable identifiers must not contain whitespace" }
    return value
}

@JvmInline @Serializable value class ProductId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class WorkId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class DivisionId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class UnitId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class SectionId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class BlockId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class SemanticAnchorId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class AccessGrantId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class EntitlementId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class FeatureId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
@JvmInline @Serializable value class ResourcePackId(val rawValue: String) { init { requireStableIdentifier(rawValue) } }
