export type Article = {
  id: string;
  category: string;
  title: string;
  summary: string;
  source: string;
  date: string;
  readTime: string;
  accent: string;
};

export const articles: Article[] = [
  {
    id: "targeted-oncology",
    category: "Genetics",
    title: "CRISPR-Cas9 Applications in Targeted Oncology Therapies",
    summary: "A comprehensive review of recent clinical trials utilizing CRISPR technology for solid tumor targeting.",
    source: "Nature Genetics",
    date: "Oct 12, 2024",
    readTime: "12 min",
    accent: "from-blue-700 via-blue-500 to-cyan-400"
  },
  {
    id: "autoimmune-biomarkers",
    category: "Immunology",
    title: "Advances in Autoimmune Biomarker Detection",
    summary: "New methodologies for early detection of rheumatoid arthritis markers in plasma samples.",
    source: "Revue Neurologique",
    date: "Sep 28, 2024",
    readTime: "8 min",
    accent: "from-cyan-700 via-teal-500 to-emerald-300"
  },
  {
    id: "novel-beta-blockers",
    category: "Cardiology",
    title: "Efficacy of Novel Beta-Blockers in Heart Failure",
    summary: "Phase III results comparing standard treatments with next-generation adrenergic receptor antagonists.",
    source: "The Lancet",
    date: "Aug 15, 2024",
    readTime: "15 min",
    accent: "from-indigo-800 via-violet-500 to-fuchsia-300"
  },
  {
    id: "pediatric-oncology",
    category: "Pharmacology",
    title: "Pharmacokinetic Variability of Monoclonal Antibodies in Pediatric Oncology",
    summary: "An investigation into the factors influencing targeted immunotherapies in pediatric populations.",
    source: "Journal of Clinical Pharmacology",
    date: "Jul 02, 2024",
    readTime: "10 min",
    accent: "from-slate-700 via-blue-400 to-sky-200"
  }
];

export const sourceParagraphs = [
  "The integration of advanced genomic sequencing in the diagnosis of non-small cell lung cancer (NSCLC) has significantly altered therapeutic paradigms. This study evaluates the efficacy of targeted tyrosine kinase inhibitors (TKIs) in patients exhibiting specific epidermal growth factor receptor (EGFR) mutations. A cohort of 450 patients was monitored over a 24-month period, assessing progression-free survival and overall response rates.",
  "Lung cancer remains a leading cause of cancer-related mortality globally. Historically, empirical chemotherapy regimens provided limited survival benefits with significant systemic toxicity. The advent of precision medicine has prompted a shift towards personalized oncology."
];

export const translatedParagraphs = [
  "Việc tích hợp giải trình tự gen tiên tiến trong chẩn đoán ung thư phổi không tế bào nhỏ (NSCLC) đã làm thay đổi đáng kể mô hình điều trị. Nghiên cứu này đánh giá hiệu quả của các thuốc ức chế tyrosine kinase (TKI) nhắm mục tiêu ở bệnh nhân có đột biến thụ thể yếu tố tăng trưởng biểu bì (EGFR). Một nhóm gồm 450 bệnh nhân được theo dõi trong 24 tháng để đánh giá thời gian sống không tiến triển và tỷ lệ đáp ứng tổng thể.",
  "Ung thư phổi vẫn là một trong những nguyên nhân hàng đầu gây tử vong liên quan đến ung thư trên toàn cầu. Trước đây, các phác đồ hóa trị theo kinh nghiệm chỉ mang lại lợi ích sống còn hạn chế và có độc tính toàn thân đáng kể. Sự ra đời của y học chính xác đã thúc đẩy chuyển dịch sang ung thư học cá thể hóa."
];
