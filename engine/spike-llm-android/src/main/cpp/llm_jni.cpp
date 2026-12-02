// JNI bridge for the llama.cpp spike. Kotlin side: dev.imaginarium.spike.llm.LlmBridge.
// The model is loaded once (nativeLoad). Each nativeGenerate call makes a fresh context,
// so answers do not share state. Greedy decoding keeps the spike reproducible.

#include <android/log.h>
#include <jni.h>

#include <functional>
#include <string>
#include <vector>

#include "llama.h"

namespace {

constexpr const char* kTag = "CasoLlmSpike";
constexpr int kContextTokens = 512;

struct Session {
    llama_model* model = nullptr;
};

std::string to_std(JNIEnv* env, jstring value) {
    const char* chars = env->GetStringUTFChars(value, nullptr);
    std::string out(chars);
    env->ReleaseStringUTFChars(value, chars);
    return out;
}

// Decodes up to max_tokens after the prompt. Each non-empty piece goes to on_piece; returning false
// stops generation. Returns an error message, or an empty string when decoding ran.
std::string decode_pieces(llama_model* model, const std::string& prompt, int max_tokens,
                          const std::function<bool(const std::string&)>& on_piece) {
    llama_context_params params = llama_context_default_params();
    params.n_ctx = kContextTokens;
    params.n_batch = kContextTokens;
    llama_context* ctx = llama_init_from_model(model, params);
    if (ctx == nullptr) {
        return "ERRO: nao foi possivel criar o contexto";
    }

    const llama_vocab* vocab = llama_model_get_vocab(model);
    std::vector<llama_token> tokens(kContextTokens);
    const int n_prompt = llama_tokenize(vocab, prompt.c_str(), static_cast<int32_t>(prompt.size()),
                                        tokens.data(), static_cast<int32_t>(tokens.size()),
                                        /*add_special=*/true, /*parse_special=*/true);
    if (n_prompt <= 0) {
        llama_free(ctx);
        return "ERRO: falha ao tokenizar";
    }
    tokens.resize(n_prompt);
    if (llama_decode(ctx, llama_batch_get_one(tokens.data(), n_prompt)) != 0) {
        llama_free(ctx);
        return "ERRO: falha no preenchimento do prompt";
    }

    llama_sampler* sampler = llama_sampler_chain_init(llama_sampler_chain_default_params());
    llama_sampler_chain_add(sampler, llama_sampler_init_greedy());

    for (int i = 0; i < max_tokens; ++i) {
        const llama_token id = llama_sampler_sample(sampler, ctx, -1);
        if (llama_vocab_is_eog(vocab, id)) {
            break;
        }
        char piece[256];
        const int n = llama_token_to_piece(vocab, id, piece, sizeof(piece), 0, /*special=*/false);
        if (n > 0 && !on_piece(std::string(piece, static_cast<size_t>(n)))) {
            break;
        }
        if (llama_decode(ctx, llama_batch_get_one(const_cast<llama_token*>(&id), 1)) != 0) {
            break;
        }
    }

    llama_sampler_free(sampler);
    llama_free(ctx);
    return "";
}

// The spike's one-answer generation: stops at the end of the first sentence (or a line break).
std::string generate(llama_model* model, const std::string& prompt, int max_tokens) {
    std::string reply;
    const std::string error = decode_pieces(model, prompt, max_tokens, [&reply](const std::string& piece) {
        reply += piece;
        return reply.find_first_of(".!?\n") == std::string::npos;
    });
    return error.empty() ? reply : error;
}

}  // namespace

extern "C" JNIEXPORT jlong JNICALL
Java_dev_imaginarium_spike_llm_LlmBridge_nativeLoad(JNIEnv* env, jobject /*thiz*/, jstring path) {
    static bool backend_ready = false;
    if (!backend_ready) {
        llama_backend_init();
        backend_ready = true;
    }
    const std::string model_path = to_std(env, path);
    llama_model_params params = llama_model_default_params();
    params.n_gpu_layers = 0;  // CPU only in this spike
    llama_model* model = llama_model_load_from_file(model_path.c_str(), params);
    if (model == nullptr) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "falha ao carregar %s", model_path.c_str());
        return 0;
    }
    return reinterpret_cast<jlong>(new Session{model});
}

// Returns UTF-8 bytes, not a jstring: a token can split a multibyte character, and
// NewStringUTF would reject the partial sequence. Kotlin decodes the bytes safely.
extern "C" JNIEXPORT jbyteArray JNICALL
Java_dev_imaginarium_spike_llm_LlmBridge_nativeGenerate(JNIEnv* env, jobject /*thiz*/, jlong handle,
                                                        jstring prompt, jint max_tokens) {
    auto* session = reinterpret_cast<Session*>(handle);
    std::string reply = "ERRO: modelo nao carregado";
    if (session != nullptr && session->model != nullptr) {
        reply = generate(session->model, to_std(env, prompt), max_tokens);
    }
    jbyteArray out = env->NewByteArray(static_cast<jsize>(reply.size()));
    env->SetByteArrayRegion(out, 0, static_cast<jsize>(reply.size()),
                            reinterpret_cast<const jbyte*>(reply.data()));
    return out;
}

// Streams each piece to sink.onToken(byte[]) while decoding, so the first sentence can reach the
// voice before generation ends. Pieces are raw bytes (a token can split a multibyte character): Kotlin
// joins them. onToken returns false to stop. Returns the error as bytes, or an empty array when it ran.
extern "C" JNIEXPORT jbyteArray JNICALL
Java_dev_imaginarium_spike_llm_LlmBridge_nativeGenerateStream(JNIEnv* env, jobject /*thiz*/, jlong handle,
                                                              jstring prompt, jint max_tokens, jobject sink) {
    auto* session = reinterpret_cast<Session*>(handle);
    std::string error = "ERRO: modelo nao carregado";
    jclass sink_class = env->GetObjectClass(sink);
    jmethodID on_token = env->GetMethodID(sink_class, "onToken", "([B)Z");
    env->DeleteLocalRef(sink_class);
    if (on_token == nullptr) {
        env->ExceptionClear();
        error = "ERRO: sink sem onToken";
    } else if (session != nullptr && session->model != nullptr) {
        const std::string text = to_std(env, prompt);
        error = decode_pieces(session->model, text, max_tokens, [&](const std::string& piece) {
            jbyteArray bytes = env->NewByteArray(static_cast<jsize>(piece.size()));
            env->SetByteArrayRegion(bytes, 0, static_cast<jsize>(piece.size()),
                                    reinterpret_cast<const jbyte*>(piece.data()));
            const jboolean keep_going = env->CallBooleanMethod(sink, on_token, bytes);
            env->DeleteLocalRef(bytes);
            return keep_going == JNI_TRUE && !env->ExceptionCheck();
        });
    }
    jbyteArray out = env->NewByteArray(static_cast<jsize>(error.size()));
    env->SetByteArrayRegion(out, 0, static_cast<jsize>(error.size()),
                            reinterpret_cast<const jbyte*>(error.data()));
    return out;
}

extern "C" JNIEXPORT void JNICALL
Java_dev_imaginarium_spike_llm_LlmBridge_nativeFree(JNIEnv* /*env*/, jobject /*thiz*/, jlong handle) {
    auto* session = reinterpret_cast<Session*>(handle);
    if (session == nullptr) {
        return;
    }
    llama_model_free(session->model);
    delete session;
}
