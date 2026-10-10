class HadithModel {
  final int id;
  final String book;
  final String bookArabic;
  final int number;
  final String title;
  final String arabic;
  final String translation;
  final String grade;
  final List<String> sanad;

  HadithModel({
    required this.id,
    required this.book,
    required this.bookArabic,
    required this.number,
    required this.title,
    required this.arabic,
    required this.translation,
    required this.grade,
    required this.sanad,
  });

  factory HadithModel.fromJson(Map<String, dynamic> json) {
    return HadithModel(
      id: json['id'] ?? 0,
      book: json['book'] ?? '',
      bookArabic: json['book_arabic'] ?? '',
      number: json['number'] ?? 0,
      title: json['title'] ?? '',
      arabic: json['arab'] ?? '',
      translation: json['terjemah'] ?? json['id_text'] ?? '',
      grade: json['grade'] ?? 'Ṣaḥīḥ',
      sanad: (json['sanad'] as List<dynamic>?)?.map((e) => e.toString()).toList() ?? [],
    );
  }
}

class BookInfo {
  final String code;
  final String title;
  final String titleArabic;
  final String author;
  final String wafat;
  final int totalHadith;
  final String description;

  const BookInfo({
    required this.code,
    required this.title,
    required this.titleArabic,
    required this.author,
    required this.wafat,
    required this.totalHadith,
    required this.description,
  });
}
