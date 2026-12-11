# Sherpa's TTS JNI reads model configurations with FindClass/GetFieldID, and
# constructs GeneratedAudio by its JVM constructor. Native method downcall
# defaults alone do not preserve the nested configuration types or members.
# Keep this product's TTS boundary only; R8/resource shrinking remain enabled.
-keep class com.k2fsa.sherpa.onnx.OfflineTts* { *; }
-keep class com.k2fsa.sherpa.onnx.GeneratedAudio* { *; }
