// JNI bridge for the Piper spike. Kotlin side: dev.imaginarium.spike.tts.TtsBridge.
// Text goes in as UTF-8. Audio comes back as float samples in [-1, 1]; the sample rate comes from
// nativeSampleRate after synthesis (22050 Hz for pt_BR-cadu-medium).

#include <android/log.h>
#include <jni.h>

#include <string>
#include <vector>

#include "piper.h"

namespace {

constexpr const char* kTag = "CasoTtsSpike";

struct Handle {
    piper_synthesizer* synth;
    int sample_rate;
};

std::string to_std(JNIEnv* env, jstring value) {
    const char* chars = env->GetStringUTFChars(value, nullptr);
    std::string out(chars);
    env->ReleaseStringUTFChars(value, chars);
    return out;
}

}  // namespace

extern "C" JNIEXPORT jlong JNICALL
Java_dev_imaginarium_spike_tts_TtsBridge_nativeCreate(JNIEnv* env, jobject /*thiz*/, jstring model,
                                                      jstring config, jstring espeak_parent) {
    const std::string model_path = to_std(env, model);
    const std::string config_path = to_std(env, config);
    const std::string espeak_path = to_std(env, espeak_parent);
    piper_synthesizer* synth = piper_create(model_path.c_str(), config_path.c_str(), espeak_path.c_str());
    if (synth == nullptr) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "piper_create falhou: %s", model_path.c_str());
        return 0;
    }
    return reinterpret_cast<jlong>(new Handle{synth, 0});
}

extern "C" JNIEXPORT jfloatArray JNICALL
Java_dev_imaginarium_spike_tts_TtsBridge_nativeSynthesize(JNIEnv* env, jobject /*thiz*/, jlong handle,
                                                          jstring text) {
    auto* h = reinterpret_cast<Handle*>(handle);
    if (h == nullptr) {
        return nullptr;
    }
    const std::string utterance = to_std(env, text);
    piper_synthesize_options options = piper_default_synthesize_options(h->synth);
    if (piper_synthesize_start(h->synth, utterance.c_str(), &options) != PIPER_OK) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "piper_synthesize_start falhou");
        return nullptr;
    }
    std::vector<float> samples;
    int rate = 0;
    piper_audio_chunk chunk{};
    while (true) {
        const int rc = piper_synthesize_next(h->synth, &chunk);
        if (rc != PIPER_OK && rc != PIPER_DONE) {
            __android_log_print(ANDROID_LOG_ERROR, kTag, "piper_synthesize_next rc=%d", rc);
            return nullptr;
        }
        // The final chunk comes back together with PIPER_DONE, so keep its samples too.
        if (chunk.num_samples > 0) {
            samples.insert(samples.end(), chunk.samples, chunk.samples + chunk.num_samples);
            rate = chunk.sample_rate;
        }
        if (rc == PIPER_DONE) {
            break;
        }
    }
    h->sample_rate = rate;
    jfloatArray out = env->NewFloatArray(static_cast<jsize>(samples.size()));
    env->SetFloatArrayRegion(out, 0, static_cast<jsize>(samples.size()), samples.data());
    return out;
}

extern "C" JNIEXPORT jint JNICALL
Java_dev_imaginarium_spike_tts_TtsBridge_nativeSampleRate(JNIEnv* /*env*/, jobject /*thiz*/, jlong handle) {
    auto* h = reinterpret_cast<Handle*>(handle);
    return h == nullptr ? 0 : h->sample_rate;
}

extern "C" JNIEXPORT void JNICALL
Java_dev_imaginarium_spike_tts_TtsBridge_nativeFree(JNIEnv* /*env*/, jobject /*thiz*/, jlong handle) {
    auto* h = reinterpret_cast<Handle*>(handle);
    if (h != nullptr) {
        piper_free(h->synth);
        delete h;
    }
}
