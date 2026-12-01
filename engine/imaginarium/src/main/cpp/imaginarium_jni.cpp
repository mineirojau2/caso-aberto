// Phase 0 "hello" bridge: proves the NDK build and the JNI call work.
#include <jni.h>

extern "C" JNIEXPORT jstring JNICALL
Java_dev_imaginarium_engine_NativeHello_helloFromNative(JNIEnv* env, jobject /* thiz */) {
    return env->NewStringUTF("Imaginarium native OK");
}
