// Perbandingan panjang teks asal RustDesk 1.5.5 (remote_page.dart,
// _handleNonIOSSoftKeyboardInput), dengan antara muka tampalan 0004. Digunakan
// oleh uji-papan-kekunci.yml untuk membuktikan ujian itu gagal tanpa tampalan.
class SoftKeyboardEdit {
  final int backspaces;
  final String text;
  const SoftKeyboardEdit(this.backspaces, this.text);

  @override
  bool operator ==(Object other) =>
      other is SoftKeyboardEdit &&
      other.backspaces == backspaces &&
      other.text == text;

  @override
  int get hashCode => Object.hash(backspaces, text);

  @override
  String toString() => 'SoftKeyboardEdit($backspaces, "$text")';
}

const kSoftKeyboardGuardLength = 1024;
const kSoftKeyboardPairs = {
  '""',
  '()',
  '[]',
  '<>',
  '{}',
  '”“',
  '《》',
  '（）',
  '【】',
};

SoftKeyboardEdit diffSoftKeyboardText(
    String oldValue, String newValue, int caret) {
  if (oldValue.isNotEmpty &&
      newValue.isNotEmpty &&
      oldValue[0] == '1' &&
      newValue[0] != '1') {
    oldValue = '';
  }
  if (newValue.length == oldValue.length) return const SoftKeyboardEdit(0, '');
  if (newValue.length < oldValue.length) return const SoftKeyboardEdit(1, '');
  return SoftKeyboardEdit(0, newValue.substring(oldValue.length));
}
