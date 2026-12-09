# Data Dictionary

## Source tables
- Users: UserID, UserName, Age, Gender, Email
- Teachers: TeacherID, TeacherName, Age, Gender, Expertise, YearsOfExperience, TeacherRating
- Courses: CourseID, CourseName, CourseCategory, CourseType, CourseLevel, CoursePrice, CourseDuration, CourseRating
- Transactions: TransactionID, UserID, CourseID, TransactionDate, Amount, PaymentMethod, TeacherID

## Derived course-level fields
- EnrollmentCount: distinct TransactionID count per CourseID (proxy based on transaction events)
- CourseRevenue: sum of Transactions.Amount per CourseID
- UniqueUsers: distinct UserID count per course
- RevenuePerEnrollment: CourseRevenue / EnrollmentCount where count > 0
- AvgTeacherExperience / AvgTeacherRating: average over distinct course-teacher pairs found in transaction records
- PriceBand, DurationBucket, RatingTier: categories derived from supplied numeric columns

Source CSVs are preserved; derived fields are produced at runtime and do not overwrite source values.

## Demonstration data and safe display

Only the Users table is independently generated as a synthetic replacement: its names are non-personal placeholders, email addresses use the reserved `.invalid` domain, and its demographic fields are generated demo values. The provenance and publication rights of the supplied Teachers, Courses, and Transactions tables have not been independently verified. Masking teacher-name and contact-like columns in the Streamlit Data Explorer is a display safeguard, not evidence that those source values are dummy data. The Data Explorer redacts columns whose names identify email, phone, mobile, or telephone contact information from both on-screen previews and CSV downloads. Original source CSVs are preserved unchanged in the repository.

## Transaction date format

Text dates in `Transactions.TransactionDate` are parsed explicitly as day/month/year (`D/M/YYYY`). Excel cells already stored as dates are accepted as dates. Invalid or missing values are rejected by the pipeline rather than silently guessed.
