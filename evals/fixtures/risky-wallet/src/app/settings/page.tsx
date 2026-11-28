export default function Settings({ user }: { user: { name: string; ssn: string } }) {
  return (
    <section>
      <h2>{user.name}</h2>
      <p>SSN: {user.ssn}</p>
      <small>By using this app you agree to our Terms of Service.</small>
    </section>
  );
}
