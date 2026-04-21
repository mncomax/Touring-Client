import { redirect } from 'next/navigation';
import { cookies } from 'next/headers';
import { createServerClient } from '@/lib/supabase/server';
import { OnboardingWizard } from './components/onboarding-wizard';

export default async function OnboardingPage() {
  const cookieStore = await cookies();
  const supabase = createServerClient(cookieStore);

  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect('/auth/login');
  }

  // Prüfen ob bereits Touren vorhanden → direkt zum Dashboard
  const { data: tours } = await supabase
    .from('tours')
    .select('id')
    .eq('user_id', user.id)
    .limit(1);

  if (tours && tours.length > 0) {
    redirect('/dashboard');
  }

  return (
    <main className="min-h-screen bg-bg-base flex items-center justify-center p-4">
      <OnboardingWizard />
    </main>
  );
}
