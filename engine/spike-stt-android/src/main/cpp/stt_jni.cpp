// JNI bridge for the whisper.cpp spike. Kotlin side: dev.imaginarium.spike.stt.SttBridge.
// Audio arrives as 16 kHz mono float samples. The transcript comes back as UTF-8 bytes.

#include <android/log.h>
#include <jni.h>

#include <string>

#include "whisper.h"

namespace {

constexpr const char* kTag = "CasoSttSpike";
constexpr int kThreads = 4;
constexpr int kBeamSize = 5;
std::string to_std(JNIEnv* env, jstring value) {
    const char* chars = env->GetStringUTFChars(value, nullptr);
    std::string out(chars);
    env->ReleaseStringUTFChars(value, chars);
    return out;
}

// Runs whisper on [data]. beam_size 1 means greedy decoding; anything larger is beam search.
std::string run_whisper(whisper_context* ctx, const float* data, int count, const std::string& lang,
                        int beam_size, int threads) {
    whisper_full_params params = whisper_full_default_params(
        beam_size > 1 ? WHISPER_SAMPLING_BEAM_SEARCH : WHISPER_SAMPLING_GREEDY);
    if (beam_size > 1) {
        params.beam_search.beam_size = beam_size;
    }
    params.language = lang.c_str();
    params.n_threads = threads;
    params.print_progress = false;
    params.print_realtime = false;
    params.print_timestamps = false;

    if (whisper_full(ctx, params, data, count) != 0) {
        return "ERRO: falha na transcrição";
    }
    std::string text;
    const int segments = whisper_full_n_segments(ctx);
    for (int i = 0; i < segments; ++i) {
        text += whisper_full_get_segment_text(ctx, i);
    }
    return text;
}

jbyteArray to_java_bytes(JNIEnv* env, const std::string& text) {
    jbyteArray out = env->NewByteArray(static_cast<jsize>(text.size()));
    env->SetByteArrayRegion(out, 0, static_cast<jsize>(text.size()),
                            reinterpret_cast<const jbyte*>(text.data()));
    return out;
}

}  // namespace

extern "C" JNIEXPORT jlong JNICALL
Java_dev_imaginarium_spike_stt_SttBridge_nativeLoad(JNIEnv* env, jobject /*thiz*/, jstring path) {
    const std::string model_path = to_std(env, path);
    whisper_context_params params = whisper_context_default_params();
    params.use_gpu = false;  // CPU only in this spike
    whisper_context* ctx = whisper_init_from_file_with_params(model_path.c_str(), params);
    if (ctx == nullptr) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "falha ao carregar %s", model_path.c_str());
        return 0;
    }
    return reinterpret_cast<jlong>(ctx);
}

extern "C" JNIEXPORT jbyteArray JNICALL
Java_dev_imaginarium_spike_stt_SttBridge_nativeTranscribe(JNIEnv* env, jobject /*thiz*/, jlong handle,
                                                          jfloatArray samples, jstring language) {
    auto* ctx = reinterpret_cast<whisper_context*>(handle);
    std::string text = "ERRO: modelo nao carregado";
    if (ctx != nullptr) {
        jsize count = env->GetArrayLength(samples);
        jfloat* data = env->GetFloatArrayElements(samples, nullptr);
        // Beam search with beam size 5, the whisper-cli default. Greedy decoding gave a different
        // transcript from whisper-cli on the same clip (see the STT spike notes in the PR).
        text = run_whisper(ctx, data, static_cast<int>(count), to_std(env, language), kBeamSize, kThreads);
        env->ReleaseFloatArrayElements(samples, data, JNI_ABORT);
    }
    return to_java_bytes(env, text);
}

// Same as nativeTranscribe, but beam size and thread count come from the caller (used by the
// configuration test). beam_size 1 is greedy. The default path above is unchanged.
extern "C" JNIEXPORT jbyteArray JNICALL
Java_dev_imaginarium_spike_stt_SttBridge_nativeTranscribeWith(JNIEnv* env, jobject /*thiz*/, jlong handle,
                                                              jfloatArray samples, jstring language,
                                                              jint beam_size, jint threads) {
    auto* ctx = reinterpret_cast<whisper_context*>(handle);
    std::string text = "ERRO: modelo nao carregado";
    if (ctx != nullptr) {
        jsize count = env->GetArrayLength(samples);
        jfloat* data = env->GetFloatArrayElements(samples, nullptr);
        text = run_whisper(ctx, data, static_cast<int>(count), to_std(env, language), beam_size, threads);
        env->ReleaseFloatArrayElements(samples, data, JNI_ABORT);
    }
    return to_java_bytes(env, text);
}

extern "C" JNIEXPORT void JNICALL
Java_dev_imaginarium_spike_stt_SttBridge_nativeFree(JNIEnv* /*env*/, jobject /*thiz*/, jlong handle) {
    auto* ctx = reinterpret_cast<whisper_context*>(handle);
    if (ctx != nullptr) {
        whisper_free(ctx);
    }
}
