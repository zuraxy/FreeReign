# Free GPU options for the heavy tier (2026-11-29)

Claude Opus 5.5, for the owner. Question: can Kaggle or Colab replace or supplement the
collaborator's laptop for `rdj analyze` (Demucs + WhisperX)? Outcome is open question Q2 in
`Decisions.md`; work item INF-1 in `Backlog.md`.

## Findings

- **TPUs don't fit.** Demucs (PyTorch) and WhisperX's ASR (CTranslate2) both need CUDA. Porting
  either to TPU (torch_xla) isn't worth it.
- **Kaggle "GPU T4 x2" works, and is the best of the free options.**
  - Sessions run up to 12 h (TPU 9 h). The weekly quota is unpublished; reports say ~30 h, sometimes up to 41 h.
  - "Save & Run All" runs headless, with no browser needed.
  - `/kaggle/working` (~20 GB) fits the ~10.5 GB of results.
  - GPU with internet requires phone verification.
  - Sources: https://gpuperhour.com/blog/free-cloud-gpus-and-credits, https://amitpandeytiktok.github.io/awesome-free-compute-2026/compute.html
- **Pick T4, not P100.** Our lock uses PyTorch 2.8 **cu128** wheels, which support Turing (T4, sm_75) but, to my knowledge, not Pascal (P100, sm_60). Not tested.
- **Estimated speed:** a T4 is comparable to or a little slower than the RTX 4060 here. Estimate ~1 min per track with `htdemucs_ft` + `large-v3`, so ~24 GPU-hours for 1,426 tracks: ~12–15 h across both T4s with `--shard` (two sessions), less with `htdemucs`. These are estimates; E3 (GPU benchmark) will calibrate them.
- **Data rights:** the audio would have to be uploaded as a private Kaggle Dataset. Kaggle's terms require rights to uploaded content, even private. Gray area; owner's call.
- **Colab free works but is the weakest.**
  - Limits are unpublished (~10–15 h a week by estimates).
  - The tab must stay open, idle sessions disconnect, and a T4 isn't guaranteed.
  - Drive's free 15 GB can't hold 4.8 GB of audio in plus 10.5 GB out.
  - Source: https://www.spheron.network/blog/google-colab-alternatives-8-gpu-clouds-compared-2026/
- **Others:**
  - Modal Starter gives ~$30 a month of compute (reported), enough for the whole job on A10/L4; needs a Modal-specific wrapper.
  - Lightning AI's free tier restarts every 4 h and its credit amounts are unclear.
  - HF ZeroGPU is for demos.
  - Source: https://aimultiple.com/free-cloud-gpu

## Recommendation

- Keep the collaborator's laptop as the primary machine: no uploads, no quota, no rights question.
- Add Kaggle only as a parallel worker on a shard if speed matters. `rdj merge` already combines results from several machines safely.

## Not verified

- Kaggle's quota numbers and P100 vs T4 assignment (third-party sources).
- cu128 compatibility with P100 (from PyTorch 2.8 release knowledge, not tested).
- All throughput estimates.
