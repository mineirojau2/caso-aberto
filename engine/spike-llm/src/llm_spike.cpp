// Phase 1 spike: load a GGUF model with llama.cpp and generate a reply.
// Prints the reply, then one machine-readable line "SPIKE_RESULT key=value ..."
// so the bench and the test script can read the numbers.
// Usage: llm_spike <model.gguf> <prompt> [max_tokens]

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

#include "llama.h"

namespace {

constexpr int kDefaultMaxTokens = 48;
constexpr int kContextTokens = 512;

double ms_since(std::chrono::steady_clock::time_point start) {
    const auto elapsed = std::chrono::steady_clock::now() - start;
    return std::chrono::duration<double, std::milli>(elapsed).count();
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "usage: %s <model.gguf> <prompt> [max_tokens]\n", argv[0]);
        return 2;
    }
    const std::string model_path = argv[1];
    const std::string prompt = argv[2];
    const int max_tokens = argc > 3 ? std::atoi(argv[3]) : kDefaultMaxTokens;

    llama_backend_init();

    auto load_start = std::chrono::steady_clock::now();
    llama_model_params model_params = llama_model_default_params();
    model_params.n_gpu_layers = 0;  // CPU only: the phone target has no CUDA; Android uses CPU first
    llama_model* model = llama_model_load_from_file(model_path.c_str(), model_params);
    if (model == nullptr) {
        std::fprintf(stderr, "failed to load model: %s\n", model_path.c_str());
        return 1;
    }
    const double load_ms = ms_since(load_start);

    llama_context_params ctx_params = llama_context_default_params();
    ctx_params.n_ctx = kContextTokens;
    ctx_params.n_batch = kContextTokens;
    llama_context* ctx = llama_init_from_model(model, ctx_params);
    if (ctx == nullptr) {
        std::fprintf(stderr, "failed to create context\n");
        llama_model_free(model);
        return 1;
    }

    const llama_vocab* vocab = llama_model_get_vocab(model);
    std::vector<llama_token> tokens(kContextTokens);
    const int n_prompt = llama_tokenize(vocab, prompt.c_str(), static_cast<int32_t>(prompt.size()),
                                        tokens.data(), static_cast<int32_t>(tokens.size()),
                                        /*add_special=*/true, /*parse_special=*/true);
    if (n_prompt <= 0) {
        std::fprintf(stderr, "tokenization failed\n");
        return 1;
    }
    tokens.resize(n_prompt);

    auto prefill_start = std::chrono::steady_clock::now();
    if (llama_decode(ctx, llama_batch_get_one(tokens.data(), n_prompt)) != 0) {
        std::fprintf(stderr, "prefill failed\n");
        return 1;
    }
    const double prefill_ms = ms_since(prefill_start);

    llama_sampler* sampler = llama_sampler_chain_init(llama_sampler_chain_default_params());
    llama_sampler_chain_add(sampler, llama_sampler_init_greedy());

    std::string reply;
    int generated = 0;
    auto decode_start = std::chrono::steady_clock::now();
    while (generated < max_tokens) {
        const llama_token id = llama_sampler_sample(sampler, ctx, -1);
        if (llama_vocab_is_eog(vocab, id)) {
            break;
        }
        char piece[256];
        const int n = llama_token_to_piece(vocab, id, piece, sizeof(piece), 0, /*special=*/false);
        if (n > 0) {
            reply.append(piece, static_cast<size_t>(n));
        }
        generated++;
        if (llama_decode(ctx, llama_batch_get_one(const_cast<llama_token*>(&id), 1)) != 0) {
            std::fprintf(stderr, "decode failed\n");
            break;
        }
    }
    const double decode_ms = ms_since(decode_start);

    std::printf("%s\n", reply.c_str());
    const double tokens_per_s = decode_ms > 0.0 ? generated * 1000.0 / decode_ms : 0.0;
    std::printf("SPIKE_RESULT runtime=llama.cpp commit=75bfc7de model=%s prompt_tokens=%d "
                "generated_tokens=%d load_ms=%.1f prefill_ms=%.1f decode_tokens_per_s=%.2f\n",
                model_path.substr(model_path.find_last_of('/') + 1).c_str(), n_prompt, generated,
                load_ms, prefill_ms, tokens_per_s);

    llama_sampler_free(sampler);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    return 0;
}
