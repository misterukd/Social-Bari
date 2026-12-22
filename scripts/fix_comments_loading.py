from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/home/FeedViewModel.kt"
s = p.read_text(encoding="utf-8")
old = """        commentsJob = viewModelScope.launch {
            feedRepository.observeComments(targetId).collect { list ->
                _activeComments.value = UiState.Success(list)
            }
        }"""
new = """        commentsJob = viewModelScope.launch {
            try {
                feedRepository.observeComments(targetId).collect { list ->
                    _activeComments.value = UiState.Success(list)
                }
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                Log.e("FeedViewModel", "Unable to load comments for targetId=$targetId", error)
                val message = error.localizedMessage
                    ?.takeIf { it.isNotBlank() }
                    ?: "কমেন্ট লোড করা যায়নি। ইন্টারনেট সংযোগ বা Firestore index পরীক্ষা করুন।"
                _activeComments.value = UiState.Error(message)
            }
        }"""
if old not in s:
    raise SystemExit("openComments block not found; refusing to patch")
s = s.replace(old, new, 1)
if "Unable to load comments for targetId=" not in s or "_activeComments.value = UiState.Error(message)" not in s:
    raise SystemExit("Comments loading error-state verification failed")
p.write_text(s, encoding="utf-8")
print("Comments listener failures now leave Loading and render a visible error.")
