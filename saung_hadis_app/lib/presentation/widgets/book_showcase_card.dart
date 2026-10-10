import 'package:flutter/material.dart';
import 'package:saung_hadis_app/core/theme/app_colors.dart';
import 'package:saung_hadis_app/core/theme/app_theme.dart';
import 'package:saung_hadis_app/data/models/hadith_model.dart';

class BookShowcaseCard extends StatelessWidget {
  final BookInfo book;
  final int index;
  final VoidCallback onTap;

  const BookShowcaseCard({
    super.key,
    required this.book,
    required this.index,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.darkSurface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.darkBorder, width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.2),
            blurRadius: 16,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header Row
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: AppColors.amberGold.withOpacity(0.12),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: AppColors.amberGold.withOpacity(0.3)),
                ),
                child: Text(
                  '${(index + 1).toString().padLeft(2, '0')} · KUTUBUT TIS‘AH',
                  style: const TextStyle(
                    color: AppColors.amberGlow,
                    fontSize: 11,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: AppColors.darkCard,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: AppColors.darkBorder),
                ),
                child: Text(
                  '${book.totalHadith} Hadis',
                  style: const TextStyle(
                    color: AppColors.textMuted,
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),

          // Arabic Book Title
          Align(
            alignment: Alignment.centerRight,
            child: Text(
              book.titleArabic,
              style: AppTheme.arabicTextStyle(fontSize: 24, color: AppColors.amberGlow),
              textDirection: TextDirection.rtl,
            ),
          ),
          const SizedBox(height: 6),

          // Latin Title & Author
          Text(
            book.title,
            style: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: AppColors.textLight,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            '${book.author} (${book.wafat})',
            style: const TextStyle(
              fontSize: 12.5,
              color: AppColors.textMuted,
            ),
          ),
          const SizedBox(height: 14),

          // Divider
          const Divider(color: AppColors.darkBorder, thickness: 1),
          const SizedBox(height: 12),

          // Description & Full-Width Button
          Text(
            book.description,
            style: const TextStyle(
              fontSize: 12,
              color: AppColors.textSecondary,
              height: 1.5,
            ),
          ),
          const SizedBox(height: 16),

          // Full-Width Action Button (Touch-Friendly)
          SizedBox(
            width: double.infinity,
            height: 42,
            child: ElevatedButton(
              onPressed: onTap,
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.amberGold.withOpacity(0.15),
                foregroundColor: AppColors.amberGlow,
                elevation: 0,
                side: const BorderSide(color: AppColors.amberGold, width: 1),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(10),
                ),
              ),
              child: const Text(
                'Buka Koleksi Kitab →',
                style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
