# perplexity_lab.py - GPT-2 perplexity as an out-of-distribution / anomaly signal.
from transformers import GPT2LMHeadModel, GPT2TokenizerFast
import torch


def compute_perplexity(text: str, model_name: str = "gpt2") -> float:
    tokenizer = GPT2TokenizerFast.from_pretrained(model_name)
    model = GPT2LMHeadModel.from_pretrained(model_name)
    model.eval()

    encodings = tokenizer(text, return_tensors="pt")
    input_ids = encodings.input_ids

    max_length = model.config.n_positions
    stride = 512
    nlls = []
    prev_end = 0

    for begin_loc in range(0, input_ids.size(1), stride):
        end_loc = min(begin_loc + max_length, input_ids.size(1))
        trg_len = end_loc - prev_end
        ids_win = input_ids[:, begin_loc:end_loc]
        target_ids = ids_win.clone()
        target_ids[:, :-trg_len] = -100

        with torch.no_grad():
            outputs = model(ids_win, labels=target_ids)
            nlls.append(outputs.loss)

        prev_end = end_loc
        if end_loc == input_ids.size(1):
            break

    return torch.exp(torch.stack(nlls).mean()).item()


if __name__ == "__main__":
    in_dist = "The patient has a persistent dry cough and a low-grade fever lasting two weeks."
    out_dist = "xkcd zphqr blorf 2931 asdfgh qwerty zzx clinic table mauve"
    print(f"In-distribution clinical text : perplexity = {compute_perplexity(in_dist):.2f}")
    print(f"Out-of-distribution gibberish : perplexity = {compute_perplexity(out_dist):.2f}")
    print("Lower perplexity = the model finds the text predictable and in-domain.")
