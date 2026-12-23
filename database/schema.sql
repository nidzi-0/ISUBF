--
-- PostgreSQL database dump
--

\restrict O2A1ntVdyjrbAqNH58i2brQMTQiJh3Z0lUa4Mp5hIvUTpRnEqXBlhkTIX7uVxeO

-- Dumped from database version 16.15
-- Dumped by pg_dump version 16.15

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: поступления; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."поступления" (
    "идентификатор" integer NOT NULL,
    "номер_документа" character varying(100) NOT NULL,
    "дата_поступления" date NOT NULL,
    "поставщик" character varying(200),
    "основание_поступления" character varying(200),
    "зарегистрировал" integer NOT NULL,
    "примечание" text,
    "дата_создания" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: acquisitions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."поступления" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.acquisitions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: журнал_действий; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."журнал_действий" (
    "идентификатор" integer NOT NULL,
    "идентификатор_пользователя" integer,
    "операция" character varying(100) NOT NULL,
    "название_сущности" character varying(100) NOT NULL,
    "идентификатор_записи" integer,
    "дата_изменения" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "подробности" text
);


--
-- Name: audit_log_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."журнал_действий" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.audit_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: авторы; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."авторы" (
    "идентификатор" integer NOT NULL,
    "фамилия" character varying(100) NOT NULL,
    "имя" character varying(100) NOT NULL,
    "отчество" character varying(100)
);


--
-- Name: authors_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."авторы" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.authors_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: книги; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."книги" (
    "идентификатор" integer NOT NULL,
    "название" character varying(300) NOT NULL,
    isbn character varying(20),
    "идентификатор_издательства" integer,
    "год_издания" integer,
    "описание" text,
    "дата_создания" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_publication_year CHECK ((("год_издания" IS NULL) OR (("год_издания" >= 1000) AND ("год_издания" <= 2100))))
);


--
-- Name: books_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."книги" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.books_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: состояния; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."состояния" (
    "идентификатор" integer NOT NULL,
    "название" character varying(100) NOT NULL,
    "описание" text
);


--
-- Name: conditions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."состояния" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.conditions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: экземпляры; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."экземпляры" (
    "идентификатор" integer NOT NULL,
    "идентификатор_книги" integer NOT NULL,
    "инвентарный_номер" character varying(50) NOT NULL,
    "идентификатор_места" integer,
    "идентификатор_состояния" integer NOT NULL,
    "в_фонде" boolean DEFAULT true NOT NULL,
    "дата_создания" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "примечание" text,
    "идентификатор_поступления" integer,
    "стоимость_поступления" numeric(12,2),
    CONSTRAINT "chk_стоимость_поступления" CHECK (("стоимость_поступления" >= (0)::numeric))
);


--
-- Name: copies_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."экземпляры" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.copies_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: жанры; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."жанры" (
    "идентификатор" integer NOT NULL,
    "название" character varying(100) NOT NULL
);


--
-- Name: genres_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."жанры" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.genres_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: перемещения; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."перемещения" (
    "идентификатор" integer NOT NULL,
    "идентификатор_экземпляра" integer NOT NULL,
    "исходное_место" integer,
    "новое_место" integer NOT NULL,
    "дата_перемещения" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "переместил" integer NOT NULL,
    "примечание" text,
    CONSTRAINT chk_different_locations CHECK ((("исходное_место" IS NULL) OR ("исходное_место" <> "новое_место")))
);


--
-- Name: movements_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."перемещения" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.movements_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: издательства; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."издательства" (
    "идентификатор" integer NOT NULL,
    "название" character varying(200) NOT NULL,
    "город" character varying(100)
);


--
-- Name: publishers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."издательства" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.publishers_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: роли; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."роли" (
    "идентификатор" integer NOT NULL,
    "название" character varying(100) NOT NULL
);


--
-- Name: roles_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."роли" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.roles_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: проверки_фонда; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."проверки_фонда" (
    "идентификатор" integer NOT NULL,
    "идентификатор_экземпляра" integer NOT NULL,
    "найден" boolean NOT NULL,
    "фактическое_место" integer,
    "фактическое_состояние" integer,
    "примечание" text,
    "номер_документа" character varying(100) NOT NULL,
    "дата_проверки" date NOT NULL,
    "проверил" integer NOT NULL,
    "дата_создания" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT "chk_результат_проверки" CHECK (((("найден" = true) AND ("фактическое_место" IS NOT NULL) AND ("фактическое_состояние" IS NOT NULL)) OR (("найден" = false) AND ("фактическое_место" IS NULL) AND ("фактическое_состояние" IS NULL))))
);


--
-- Name: stock_check_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."проверки_фонда" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.stock_check_items_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: места_хранения; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."места_хранения" (
    "идентификатор" integer NOT NULL,
    "название" character varying(150) NOT NULL,
    "тип_места" character varying(50) NOT NULL,
    "код_места" character varying(50) NOT NULL,
    "описание" text
);


--
-- Name: storage_locations_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."места_хранения" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.storage_locations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: учетные_записи; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."учетные_записи" (
    "идентификатор" integer NOT NULL,
    "логин" character varying(100) NOT NULL,
    "хэш_пароля" text NOT NULL,
    "идентификатор_роли" integer NOT NULL,
    "активна" boolean DEFAULT true NOT NULL,
    "дата_создания" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."учетные_записи" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.users_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: списание; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."списание" (
    "идентификатор" integer NOT NULL,
    "идентификатор_экземпляра" integer NOT NULL,
    "номер_документа" character varying(100) NOT NULL,
    "дата_списания" date NOT NULL,
    "причина" text NOT NULL,
    "оформил_списание" integer NOT NULL,
    "примечание" text,
    "дата_создания" timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: withdrawals_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."списание" ALTER COLUMN "идентификатор" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.withdrawals_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: авторы_книг; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."авторы_книг" (
    "идентификатор_книги" integer NOT NULL,
    "идентификатор_автора" integer NOT NULL
);


--
-- Name: жанры_книг; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."жанры_книг" (
    "идентификатор_книги" integer NOT NULL,
    "идентификатор_жанра" integer NOT NULL
);


--
-- Name: поступления acquisitions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."поступления"
    ADD CONSTRAINT acquisitions_pkey PRIMARY KEY ("идентификатор");


--
-- Name: журнал_действий audit_log_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."журнал_действий"
    ADD CONSTRAINT audit_log_pkey PRIMARY KEY ("идентификатор");


--
-- Name: авторы authors_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."авторы"
    ADD CONSTRAINT authors_pkey PRIMARY KEY ("идентификатор");


--
-- Name: авторы_книг book_authors_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."авторы_книг"
    ADD CONSTRAINT book_authors_pkey PRIMARY KEY ("идентификатор_книги", "идентификатор_автора");


--
-- Name: жанры_книг book_genres_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."жанры_книг"
    ADD CONSTRAINT book_genres_pkey PRIMARY KEY ("идентификатор_книги", "идентификатор_жанра");


--
-- Name: книги books_isbn_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."книги"
    ADD CONSTRAINT books_isbn_key UNIQUE (isbn);


--
-- Name: книги books_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."книги"
    ADD CONSTRAINT books_pkey PRIMARY KEY ("идентификатор");


--
-- Name: состояния conditions_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."состояния"
    ADD CONSTRAINT conditions_name_key UNIQUE ("название");


--
-- Name: состояния conditions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."состояния"
    ADD CONSTRAINT conditions_pkey PRIMARY KEY ("идентификатор");


--
-- Name: экземпляры copies_inventory_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."экземпляры"
    ADD CONSTRAINT copies_inventory_number_key UNIQUE ("инвентарный_номер");


--
-- Name: экземпляры copies_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."экземпляры"
    ADD CONSTRAINT copies_pkey PRIMARY KEY ("идентификатор");


--
-- Name: жанры genres_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."жанры"
    ADD CONSTRAINT genres_name_key UNIQUE ("название");


--
-- Name: жанры genres_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."жанры"
    ADD CONSTRAINT genres_pkey PRIMARY KEY ("идентификатор");


--
-- Name: перемещения movements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."перемещения"
    ADD CONSTRAINT movements_pkey PRIMARY KEY ("идентификатор");


--
-- Name: издательства publishers_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."издательства"
    ADD CONSTRAINT publishers_name_key UNIQUE ("название");


--
-- Name: издательства publishers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."издательства"
    ADD CONSTRAINT publishers_pkey PRIMARY KEY ("идентификатор");


--
-- Name: роли roles_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."роли"
    ADD CONSTRAINT roles_name_key UNIQUE ("название");


--
-- Name: роли roles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."роли"
    ADD CONSTRAINT roles_pkey PRIMARY KEY ("идентификатор");


--
-- Name: проверки_фонда stock_check_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."проверки_фонда"
    ADD CONSTRAINT stock_check_items_pkey PRIMARY KEY ("идентификатор");


--
-- Name: места_хранения storage_locations_code_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."места_хранения"
    ADD CONSTRAINT storage_locations_code_key UNIQUE ("код_места");


--
-- Name: места_хранения storage_locations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."места_хранения"
    ADD CONSTRAINT storage_locations_pkey PRIMARY KEY ("идентификатор");


--
-- Name: проверки_фонда uq_check_copy; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."проверки_фонда"
    ADD CONSTRAINT uq_check_copy UNIQUE ("номер_документа", "дата_проверки", "идентификатор_экземпляра");


--
-- Name: учетные_записи users_login_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."учетные_записи"
    ADD CONSTRAINT users_login_key UNIQUE ("логин");


--
-- Name: учетные_записи users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."учетные_записи"
    ADD CONSTRAINT users_pkey PRIMARY KEY ("идентификатор");


--
-- Name: списание withdrawals_copy_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."списание"
    ADD CONSTRAINT withdrawals_copy_id_key UNIQUE ("идентификатор_экземпляра");


--
-- Name: списание withdrawals_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."списание"
    ADD CONSTRAINT withdrawals_pkey PRIMARY KEY ("идентификатор");


--
-- Name: поступления acquisitions_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."поступления"
    ADD CONSTRAINT acquisitions_created_by_fkey FOREIGN KEY ("зарегистрировал") REFERENCES public."учетные_записи"("идентификатор");


--
-- Name: журнал_действий audit_log_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."журнал_действий"
    ADD CONSTRAINT audit_log_user_id_fkey FOREIGN KEY ("идентификатор_пользователя") REFERENCES public."учетные_записи"("идентификатор");


--
-- Name: авторы_книг book_authors_author_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."авторы_книг"
    ADD CONSTRAINT book_authors_author_id_fkey FOREIGN KEY ("идентификатор_автора") REFERENCES public."авторы"("идентификатор");


--
-- Name: авторы_книг book_authors_book_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."авторы_книг"
    ADD CONSTRAINT book_authors_book_id_fkey FOREIGN KEY ("идентификатор_книги") REFERENCES public."книги"("идентификатор");


--
-- Name: жанры_книг book_genres_book_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."жанры_книг"
    ADD CONSTRAINT book_genres_book_id_fkey FOREIGN KEY ("идентификатор_книги") REFERENCES public."книги"("идентификатор");


--
-- Name: жанры_книг book_genres_genre_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."жанры_книг"
    ADD CONSTRAINT book_genres_genre_id_fkey FOREIGN KEY ("идентификатор_жанра") REFERENCES public."жанры"("идентификатор");


--
-- Name: книги books_publisher_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."книги"
    ADD CONSTRAINT books_publisher_id_fkey FOREIGN KEY ("идентификатор_издательства") REFERENCES public."издательства"("идентификатор");


--
-- Name: экземпляры copies_book_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."экземпляры"
    ADD CONSTRAINT copies_book_id_fkey FOREIGN KEY ("идентификатор_книги") REFERENCES public."книги"("идентификатор");


--
-- Name: экземпляры copies_condition_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."экземпляры"
    ADD CONSTRAINT copies_condition_id_fkey FOREIGN KEY ("идентификатор_состояния") REFERENCES public."состояния"("идентификатор");


--
-- Name: экземпляры copies_storage_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."экземпляры"
    ADD CONSTRAINT copies_storage_location_id_fkey FOREIGN KEY ("идентификатор_места") REFERENCES public."места_хранения"("идентификатор");


--
-- Name: проверки_фонда fk_check_user; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."проверки_фонда"
    ADD CONSTRAINT fk_check_user FOREIGN KEY ("проверил") REFERENCES public."учетные_записи"("идентификатор");


--
-- Name: экземпляры fk_экземпляры_поступления; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."экземпляры"
    ADD CONSTRAINT "fk_экземпляры_поступления" FOREIGN KEY ("идентификатор_поступления") REFERENCES public."поступления"("идентификатор");


--
-- Name: перемещения movements_copy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."перемещения"
    ADD CONSTRAINT movements_copy_id_fkey FOREIGN KEY ("идентификатор_экземпляра") REFERENCES public."экземпляры"("идентификатор");


--
-- Name: перемещения movements_from_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."перемещения"
    ADD CONSTRAINT movements_from_location_id_fkey FOREIGN KEY ("исходное_место") REFERENCES public."места_хранения"("идентификатор");


--
-- Name: перемещения movements_moved_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."перемещения"
    ADD CONSTRAINT movements_moved_by_fkey FOREIGN KEY ("переместил") REFERENCES public."учетные_записи"("идентификатор");


--
-- Name: перемещения movements_to_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."перемещения"
    ADD CONSTRAINT movements_to_location_id_fkey FOREIGN KEY ("новое_место") REFERENCES public."места_хранения"("идентификатор");


--
-- Name: проверки_фонда stock_check_items_actual_condition_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."проверки_фонда"
    ADD CONSTRAINT stock_check_items_actual_condition_id_fkey FOREIGN KEY ("фактическое_состояние") REFERENCES public."состояния"("идентификатор");


--
-- Name: проверки_фонда stock_check_items_actual_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."проверки_фонда"
    ADD CONSTRAINT stock_check_items_actual_location_id_fkey FOREIGN KEY ("фактическое_место") REFERENCES public."места_хранения"("идентификатор");


--
-- Name: проверки_фонда stock_check_items_copy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."проверки_фонда"
    ADD CONSTRAINT stock_check_items_copy_id_fkey FOREIGN KEY ("идентификатор_экземпляра") REFERENCES public."экземпляры"("идентификатор");


--
-- Name: учетные_записи users_role_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."учетные_записи"
    ADD CONSTRAINT users_role_id_fkey FOREIGN KEY ("идентификатор_роли") REFERENCES public."роли"("идентификатор");


--
-- Name: списание withdrawals_copy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."списание"
    ADD CONSTRAINT withdrawals_copy_id_fkey FOREIGN KEY ("идентификатор_экземпляра") REFERENCES public."экземпляры"("идентификатор");


--
-- Name: списание withdrawals_withdrawn_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."списание"
    ADD CONSTRAINT withdrawals_withdrawn_by_fkey FOREIGN KEY ("оформил_списание") REFERENCES public."учетные_записи"("идентификатор");


--
-- PostgreSQL database dump complete
--

\unrestrict O2A1ntVdyjrbAqNH58i2brQMTQiJh3Z0lUa4Mp5hIvUTpRnEqXBlhkTIX7uVxeO

