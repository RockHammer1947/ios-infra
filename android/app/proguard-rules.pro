-keepattributes *Annotation*
# sherpa-onnx's JNI bridge resolves Kotlin API methods by their declared names.
-keep class com.k2fsa.sherpa.onnx.** { *; }
