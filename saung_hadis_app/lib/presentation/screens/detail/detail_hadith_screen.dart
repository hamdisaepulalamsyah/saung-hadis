import 'package:flutter/material.dart';
import 'package:saung_hadis_app/core/theme/app_colors.dart';
import 'package:saung_hadis_app/core/theme/app_theme.dart';
import 'package:saung_hadis_app/data/models/hadith_model.dart';

class DetailHadithScreen extends StatelessWidget {
  final HadithModel hadith;

  const DetailHadithScreen({super.key, required this.hadith});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: AppColors.darkBg,
        elevation: 0,
        title: Text(
          '${hadith.book} #${hadith.number}',
          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.bookmark_border),
            onPressed: () {},
          ),
          IconButton(
            icon: const Icon(Icons.share_outlined),
            onPressed: () {},
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Status Badges Row
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(
                    color: AppColors.emeraldPrimary.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: AppColors.emeraldPrimary),
                  ),
                  child: Text(
                    hadith.grade,
                    style: const TextStyle(
                      color: AppColors.emeraldPrimary,
                      fontWeight: FontWeight.bold,
                      fontSize: 12,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Text(
                  hadith.title,
                  style: const TextStyle(color: AppColors.textMuted, fontSize: 13),
                ),
              ],
            ),
            const SizedBox(height: 20),

            // Arabic Matan Card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: AppColors.darkSurface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppColors.darkBorder),
              ),
              child: Text(
                hadith.arabic,
                style: AppTheme.arabicTextStyle(fontSize: 22, color: AppColors.amberGlow),
                textDirection: TextDirection.rtl,
                textAlign: TextAlign.right,
              ),
            ),
            const SizedBox(height: 16),

            // Action Pills Bar
            Row(
              children: [
                _buildActionButton(Icons.copy, 'Salin Teks Arab', () {}),
                const SizedBox(width: 8),
                _buildActionButton(Icons.translate, 'Salin Arti', () {}),
                const SizedBox(width: 8),
                _buildActionButton(Icons.flag_outlined, 'Lapor', () {}),
              ],
            ),
            const SizedBox(height: 24),

            // Indonesian Translation Container
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: AppColors.darkCard,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: AppColors.darkBorder),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'TERJEMAHAN BAHASA INDONESIA',
                    style: TextStyle(
                      color: AppColors.amberGold,
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 0.5,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    hadith.translation,
                    style: const TextStyle(
                      fontSize: 14.5,
                      color: AppColors.textLight,
                      height: 1.7,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 28),

            // Silsilah Sanad Section (Genealogi Guru - Murid)
            const Text(
              'Silsilah Rantai Sanad (Guru & Murid)',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: AppColors.textLight,
              ),
            ),
            const SizedBox(height: 14),

            // Vertical Sanad Flow
            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: hadith.sanad.length,
              separatorBuilder: (ctx, i) => Center(
                child: Container(
                  width: 2,
                  height: 18,
                  color: AppColors.amberGold.withOpacity(0.4),
                ),
              ),
              itemBuilder: (ctx, i) {
                final rawiName = hadith.sanad[i];
                final isRasulullah = i == 0;
                final isMukhrij = i == hadith.sanad.length - 1;

                return Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  decoration: BoxDecoration(
                    color: AppColors.darkSurface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: isRasulullah
                          ? AppColors.emeraldPrimary
                          : isMukhrij
                              ? AppColors.amberGold
                              : AppColors.darkBorder,
                    ),
                  ),
                  child: Row(
                    children: [
                      CircleAvatar(
                        radius: 12,
                        backgroundColor: AppColors.darkCard,
                        child: Text(
                          '${i + 1}',
                          style: const TextStyle(fontSize: 11, color: AppColors.textMuted),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          rawiName,
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w600,
                            color: isRasulullah ? AppColors.emeraldPrimary : AppColors.textLight,
                          ),
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.darkCard,
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          isRasulullah ? 'Nabi ﷺ' : isMukhrij ? 'Mukhrij' : 'Rawi Tsiqah',
                          style: const TextStyle(fontSize: 10, color: AppColors.textMuted),
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
            const SizedBox(height: 32),
          ],
        ),
      ),
    );
  }

  Widget _buildActionButton(IconData icon, String label, VoidCallback onTap) {
    return Expanded(
      child: OutlinedButton.icon(
        onPressed: onTap,
        icon: Icon(icon, size: 14, color: AppColors.textSecondary),
        label: Text(label, style: const TextStyle(fontSize: 11, color: AppColors.textSecondary)),
        style: OutlinedButton.styleFrom(
          side: const BorderSide(color: AppColors.darkBorder),
          padding: const EdgeInsets.symmetric(vertical: 8),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
      ),
    );
  }
}
